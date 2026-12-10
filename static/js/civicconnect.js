/* Private complaint drafts. Draft contents live only in this pane and the API. */
const CivicConnect = (() => {
  const api = '/api/civicconnect/complaints';
  const el = (name) => document.getElementById('civic-' + name);
  const show = (name, visible) => el(name).classList.toggle('hidden', !visible);
  let session = null;
  let draft = null;
  let preview = null;
  let listVersion = 0;
  let editorVersion = 0;
  let category = null;
  let mapDistrict = null;
  let providerConfirmed = false;
  const issueLabels = {
    water: {no_supply: 'No piped supply', irregular_supply: 'Irregular supply', low_pressure: 'Low pressure',
      quality: 'Suspected water-quality issue', supply_leak: 'Suspected water-main or supply-pipe leak'},
    electricity: {outage: 'Power loss or recurring cuts', voltage: 'Voltage fluctuations',
      equipment: 'Distribution equipment fault', meter: 'Meter issue', billing: 'Billing issue'},
    roads: {pothole: 'Pothole', surface: 'Broken road surface', trench: 'Unrepaired trench',
      sign_marking: 'Damaged road sign or marking', bridge_flyover: 'Bridge or flyover damage'},
    streetlights: {single_out: 'Single lamp out', multiple_out: 'Several lamps out', intermittent: 'Flickering or intermittent',
      daylight: 'On during daylight', damaged_fixture: 'Damaged fixture or pole'},
    garbage: {missed_collection: 'Missed collection', overflowing_bin: 'Overflowing public bin',
      suspected_dumping: 'Suspected dumping in a public place'},
    drainage: {blocked_storm_drain: 'Blocked storm drain or inlet', waterlogging: 'Rainwater waterlogging',
      sewer_overflow: 'Sewer overflow or backup', cover_fault: 'Missing or damaged cover',
      unclear: 'Drainage fault, type unclear'}
  };
  const detailFields = ['issue_type', 'summary', 'symptoms'];
  const drainageLocationFields = {'drainage-site': 'site', asset_id: 'asset_id', asset_type: 'asset_type'};
  const municipalHandoffs = ['roads', 'streetlights', 'garbage', 'drainage'];
  const garbageSiteFields = ['site', 'bin_id'];
  const lightLocationFields = ['locator', 'pole_number'];
  const stretchFields = ['road_name', 'stretch', 'direction_lane'];
  const sourceFields = ['description', 'locality', 'city', 'state', 'district_context'];

  function clearHandoff() {
    show('handoff', false);
    show('channel', false);
    el('copy-text').value = '';
    el('routing').textContent = '';
    el('care').textContent = '';
  }

  function updateHazard() {
    const description = el('description').value;
    const drainageContext = /\b(?:drains?|drainage|sewer\w*|sewage|manholes?|flood\w*|water[ -]?log\w*|storm[ -]?water)\b/i;
    const drainageDanger = /\b(?:immediate danger|life[ -]threatening|trapped|drown\w*|swept away|fell|open manhole|live wires?|sparking)\b/i;
    show('drainage-danger', category === 'drainage' || (drainageContext.test(description) && drainageDanger.test(description)));
    const words = [description];
    if (category === 'electricity' || category === 'streetlights') words.push(el('summary').value, el('symptoms').value);
    const danger = /\bspark(?:s|ing)\b|\b(?:fallen|downed|snapped|dangling|broken)\b.{0,32}\b(?:wires?|lines?|cables?)\b|\b(?:wires?|lines?|cables?)\b.{0,32}\b(?:fallen|down|snapped|dangling|on the (?:ground|road))\b/i;
    const publicLighting = /\bstreet[ -]?(?:lights?|lamps?|lighting)\b/i.test(words.join(' '));
    const publicDanger = /\b(?:sparks?|sparking|arcing|electric shock|electrocution|immediate (?:electrical )?danger|(?:exposed|live|bare) wires?|wires? (?:are |is )?(?:exposed|live|hanging|down))\b/i;
    const streetlightDanger = (publicLighting || category === 'streetlights')
      && words.some(text => publicDanger.test(text) || danger.test(text));
    show('streetlight-danger', streetlightDanger);
    show('hazard', el('hazard-flag').checked || (!streetlightDanger && words.some(text => danger.test(text))));
  }

  function needsDrainChoice() {
    return category === 'garbage'
      && /\b(?:drains?|drainage|sewers?|sewage|sewerage|storm[ -]?water|manholes?)\b/i.test(el('description').value);
  }

  function displayCategoryChoice() {
    const choice = el('category').value;
    show('structured', !!category && category === choice);
    show('general-preview', !choice);
    show('prepare', !!choice && choice !== category);
  }

  async function suggestCategory() {
    if (!session || !validDescription()) return;
    const active = session;
    const version = ++editorVersion;
    el('category-hint').textContent = 'Checking the description…';
    try {
      const result = await request(active, '/category/suggest', 'POST', {description: el('description').value});
      if (session !== active || version !== editorVersion) return;
      el('category').value = result.category || '';
      el('category-hint').textContent = result.guidance;
      preview = null;
      show('preview', false);
      displayCategoryChoice();
    } catch {
      if (session === active && version === editorVersion) el('category-hint').textContent = 'Choose a category or preview a general draft.';
    }
  }

  function applyDistrict() {
    if (!mapDistrict) return;
    el('district_context').value = mapDistrict;
    mapDistrict = null;
    show('use-district', false);
    el('district_context').dispatchEvent(new Event('input', {bubbles: true}));
  }

  function useDistrict(name) {
    if (!session) return;
    mapDistrict = name;
    if (el('fields').disabled) return;
    const current = el('district_context').value.trim();
    if (current && current !== name) {
      el('use-district').textContent = 'Use ' + name + ' district from map';
      show('use-district', true);
    } else {
      applyDistrict();
    }
  }

  function setCategory(selected, details = {}) {
    category = selected;
    providerConfirmed = false;
    el('category').value = selected || '';
    el('category-hint').textContent = '';
    displayCategoryChoice();
    show('hazard-control', category !== 'water');
    const roads = category === 'roads';
    const lights = category === 'streetlights';
    const garbage = category === 'garbage';
    const drainage = category === 'drainage';
    const utility = category === 'electricity' ? 'TGSPDCL' : 'HMWSSB';
    show('road-location', roads);
    show('light-location', lights);
    show('garbage-location', garbage);
    show('drainage-location', drainage);
    show('garbage-drain', needsDrainChoice());
    show('timing-group', !roads);
    el('review-title').textContent = lights ? 'Review streetlight complaint' : roads ? 'Review road complaint' : 'Review ' + category + ' complaint';
    el('issue-label').textContent = ({drainage: 'Drainage or sewerage issue', garbage: 'Garbage issue', streetlights: 'Streetlight fault', roads: 'Road defect', electricity: 'Electricity issue'})[category] || 'Water issue';
    el('observation-label').textContent = ({drainage: 'Observed condition', garbage: 'Observed condition', streetlights: 'Observed lighting fault', roads: 'Observed road defect'})[category] || 'What did you observe?';
    el('issue_type').replaceChildren(new Option('Choose what you observed', ''));
    for (const [id, label] of Object.entries(issueLabels[category] || {})) el('issue_type').add(new Option(label, id));
    el('provider-label').textContent = drainage ? 'Who maintains the reported asset?' : garbage ? 'Which municipality provides waste collection at this site?' : lights ? 'Who maintains this public light or stretch?' : roads ? 'Who maintains this specific stretch?' : 'Who supplies the affected connection or area?';
    if (drainage) {
      el('provider').replaceChildren(
        new Option('Authority unknown', 'unknown'),
        new Option('I confirm GHMC maintains this asset', 'ghmc'),
        new Option('I confirm Cyberabad Municipal Corporation maintains this asset', 'cyberabad'),
        new Option('I confirm Malkajgiri Municipal Corporation maintains this asset', 'malkajgiri'),
        new Option('I confirm HMWSSB maintains this asset', 'hmwssb'),
        new Option('Conflicting information', 'conflicting'),
        new Option('Other authority', 'other')
      );
    } else if (garbage) {
      el('provider').replaceChildren(
        new Option('Municipality unknown', 'unknown'),
        new Option('I confirm Greater Hyderabad Municipal Corporation (GHMC)', 'ghmc'),
        new Option('I confirm Cyberabad Municipal Corporation', 'cyberabad'),
        new Option('I confirm Malkajgiri Municipal Corporation', 'malkajgiri'),
        new Option('A different municipality', 'other')
      );
    } else el('provider').replaceChildren(...(lights ? [
      new Option('Maintainer unknown', 'unknown'),
      new Option('I confirm GHMC maintains this light or stretch', 'ghmc'),
      new Option('A different maintainer', 'other')
    ] : roads ? [
      new Option('Authority unknown', 'unknown'),
      new Option('I confirm GHMC maintains this stretch', 'ghmc'),
      new Option('I confirm Telangana Roads & Buildings maintains this stretch', 'telangana_rb'),
      new Option('I confirm NHAI maintains this stretch', 'nhai'),
      new Option('Conflicting ownership information', 'conflicting'),
      new Option('A different authority', 'other')
    ] : [
      new Option('Provider unknown', 'unknown'),
      new Option('I confirm ' + utility + ' supplies this Hyderabad-area location', utility.toLowerCase()),
      new Option('A different provider', 'other')
    ]));
    el('confirm-label').textContent = drainage
      ? 'I reviewed the complaint and confirm the site, asset type, and authority selection.'
      : garbage
      ? 'I reviewed the complaint and confirm the affected site and municipality selection.'
      : lights
      ? 'I reviewed the complaint and confirm the public light location and maintainer selection.'
      : roads
      ? 'I reviewed the complaint and confirm the reported stretch and authority selection.'
      : 'I reviewed the complaint and confirm the reported location and provider selection.';
    el('save-details').textContent = lights ? 'Save streetlight draft' : roads ? 'Save road draft' : 'Save ' + category + ' draft';
    for (const field of [...detailFields, ...stretchFields, ...lightLocationFields, ...garbageSiteFields, 'timing']) el(field).value = details[field] || '';
    const providerField = {drainage: 'authority', garbage: 'municipality', streetlights: 'maintainer', roads: 'authority'}[category] || 'provider';
    el('provider').value = details[providerField] || 'unknown';
    el('drain_intent').value = details.drain_intent || 'unknown';
    for (const [id, field] of Object.entries(drainageLocationFields)) {
      el(id).value = details[field] || (field === 'asset_type' ? 'unknown' : '');
    }
    el('review-hint').textContent = '';
    updateHazard();
    el('confirm').checked = false;
    el('approve').disabled = true;
    clearHandoff();
  }

  function resetEditor(record = null) {
    ++editorVersion;
    draft = record;
    if (!el('fields').disabled) {
      mapDistrict = null;
      show('use-district', false);
    }

    preview = null;
    el('form').reset();
    for (const field of sourceFields) {
      el(field).value = record?.[field] ?? '';
    }
    el('hazard-flag').checked = !!record?.electricity?.immediate_hazard;
    const selected = Object.keys(issueLabels).find(key => record?.[key]) || null;
    setCategory(selected, record?.[selected] || {});
    el('description').setCustomValidity('');
    el('form-title').textContent = record ? 'Edit complaint' : 'New complaint';
    el('preview-text').textContent = '';
    el('preview-location').textContent = '';
    el('message').textContent = '';
    show('new', !!record);
    show('preview', false);
  }

  function clearSession() {
    session?.controller.abort();
    session = null;
    mapDistrict = null;
    show('use-district', false);
    resetEditor();
    el('fields').disabled = false;
    el('review-fields').disabled = false;
    el('save').disabled = false;
    el('list').replaceChildren();
    el('list-status').textContent = '';
    show('workspace', false);
    show('gate', true);
    show('login', !HYBO.currentUser);
    el('access').textContent = HYBO.currentUser
      ? 'An active citizen account is required to manage drafts.'
      : 'Sign in with your citizen account to manage your drafts.';
  }

  function syncSession() {
    const user = HYBO.currentUser;
    if (user?.role === 'CITIZEN' && user.status === 'active' && HYBO.token) {
      if (session?.owner === user.id && session.token === HYBO.token) return;
      clearSession();
      session = { owner: user.id, token: HYBO.token, controller: new AbortController() };
      show('workspace', true);
      show('gate', false);
      if (document.getElementById('tab-civicconnect').classList.contains('active')) reload();
    } else {
      clearSession();
    }
  }

  async function request(active, path = '', method = 'GET', body) {
    const res = await fetch(api + path, {
      method, signal: active.controller.signal, cache: 'no-store',
      headers: { Authorization: 'Bearer ' + active.token, 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    if (active === session && res.status === 401) HYBO.logout();
    if (active === session && res.status === 403) clearSession();
    if (!res.ok) {
      const error = await res.json().catch(() => ({}));
      throw new Error(typeof error.detail === 'string' ? error.detail : 'Check the fields and try again.');
    }
    return res.json();
  }

  async function reload() {
    const active = session;
    if (!active) return;
    const version = ++listVersion;
    el('list-status').textContent = 'Loading drafts…';
    try {
      const records = await request(active);
      if (active !== session || version !== listVersion) return;
      el('list').replaceChildren();
      for (const record of records) {
        const item = document.createElement('li');
        const label = document.createElement('span');
        label.textContent = record.description;
        const edit = document.createElement('button');
        edit.type = 'button';
        edit.className = 'btn btn-secondary';
        edit.textContent = 'Edit draft';
        edit.addEventListener('click', () => openDraft(record.id));
        item.append(label, edit);
        el('list').append(item);
      }
      el('list-status').textContent = records.length ? '' : 'No saved drafts yet.';
    } catch (error) {
      if (active === session && version === listVersion) el('list-status').textContent = 'Could not load drafts. Select Reload to retry.';
    }
  }

  // Serialize editor actions so a late read or save cannot replace a newer edit.
  async function editRequest(action) {
    const active = session;
    if (!active || el('fields').disabled) return;
    ++editorVersion;
    el('fields').disabled = true;
    el('review-fields').disabled = true;
    el('save').disabled = true;
    try {
      await action(active);
    } catch (error) {
      if (active === session) el('message').textContent = error.message;
    } finally {
      if (active === session) {
        el('fields').disabled = false;
        el('review-fields').disabled = false;
        el('save').disabled = false;
        if (mapDistrict) useDistrict(mapDistrict);
      }
    }
  }

  function openDraft(id) {
    mapDistrict = null;
    show('use-district', false);
    return editRequest(async (active) => {
      const record = await request(active, '/' + encodeURIComponent(id));
      if (active !== session) return;
      resetEditor(record);
      el('message').textContent = 'Draft opened for editing.';
      el('form').scrollIntoView({ block: 'nearest' });
      if (category && record[category + '_reviewed_at']) await loadHandoff(active);
    });
  }

  function previewDraft(event) {
    event.preventDefault();
    if (!session || el('category').value) return;
    if (category) setCategory(null);
    const fields = Object.fromEntries(new FormData(el('form')));
    if (!fields.description.trim()) {
      el('description').setCustomValidity('Describe the issue in your own words.');
      el('description').reportValidity();
      return;
    }
    for (const field of ['locality', 'city', 'state', 'district_context']) fields[field] = fields[field].trim() || null;
    preview = fields;
    el('preview-text').textContent = fields.description;
    el('preview-location').textContent = [fields.locality, fields.city, fields.state, fields.district_context && 'District: ' + fields.district_context].filter(Boolean).join(', ') || 'Location unspecified';
    el('message').textContent = '';
    show('preview', true);
    el('preview-title').focus();
  }

  function save() {
    if (!preview) return;
    return editRequest(async (active) => {
      const changes = Object.fromEntries(Object.entries(preview).filter(([key, value]) => !draft || value !== draft[key]));
      for (const key of Object.keys(issueLabels)) {
        if (draft?.[key]) changes[key] = null;
      }
      const record = draft
        ? await request(active, '/' + encodeURIComponent(draft.id), 'PATCH', {...changes, expected_updated_at: draft.updated_at})
        : await request(active, '', 'POST', changes);
      if (active !== session) return;
      resetEditor(record);
      el('message').textContent = 'Draft saved.';
      reload();
    });
  }

  function validDescription() {
    el('description').setCustomValidity(el('description').value.trim() ? '' : 'Describe the issue in your own words.');
    return el('description').reportValidity();
  }

  async function prepare(selected) {
    const active = session;
    if (!active || !validDescription()) return;
    setCategory(selected);
    preview = null;
    show('preview', false);
    const version = ++editorVersion;
    el('review-hint').textContent = 'Preparing suggestions. You can also fill in the details yourself.';
    try {
      const data = await request(active, '/' + selected + '/suggest', 'POST', {description: el('description').value});
      if (session !== active || version !== editorVersion) return;
      setCategory(selected, data.details);
      el('review-hint').textContent = data.guidance;
    } catch (error) {
      if (session === active && version === editorVersion) el('review-hint').textContent = 'Enter your observations for manual review.';
    }
  }

  function invalidateReview(event) {
    ++editorVersion;
    clearHandoff();
    el('confirm').checked = false;
    el('approve').disabled = true;
    const field = event.target.id.slice('civic-'.length);
    if (['locality', 'city', 'state'].includes(field) || (category === 'roads' && stretchFields.includes(field)) ||
        (category === 'streetlights' && lightLocationFields.includes(field)) ||
        (category === 'garbage' && garbageSiteFields.includes(field)) ||
        (category === 'drainage' && Object.hasOwn(drainageLocationFields, field))) {
      el('provider').value = 'unknown';
      providerConfirmed = false;
    }
    if (event.target === el('provider')) providerConfirmed = true;
    if (field === 'description' && category === 'garbage') {
      show('garbage-drain', needsDrainChoice());
      el('drain_intent').value = 'unknown';
    }
    updateHazard();
    el('review-hint').textContent = 'Review the details and confirm the location before approving.';
    el('message').textContent = '';
  }

  function saveDetails(approve) {
    if (!validDescription()) return;
    if (approve && !el('confirm').checked) return;
    const fields = Object.fromEntries(sourceFields.map(k => [k, k === 'description' ? el(k).value : el(k).value.trim() || null]));
    const details = Object.fromEntries(detailFields.map(k => [k, el(k).value.trim()]));
    details.issue_type ||= null;
    fields[category] = details;
    const roads = category === 'roads';
    const lights = category === 'streetlights';
    const garbage = category === 'garbage';
    const drainage = category === 'drainage';
    if (drainage) {
      for (const [id, field] of Object.entries(drainageLocationFields)) details[field] = el(id).value.trim();
      details.timing = el('timing').value.trim();
      details.authority = el('provider').value;
      if (draft && providerConfirmed) fields.confirm_drainage_authority_for_asset = true;
    } else if (garbage) {
      for (const field of garbageSiteFields) details[field] = el(field).value.trim();
      details.timing = el('timing').value.trim();
      details.municipality = el('provider').value;
      details.drain_intent = needsDrainChoice() ? el('drain_intent').value : 'unknown';
      if (draft && providerConfirmed) fields.confirm_garbage_municipality_for_site = true;
    } else if (lights) {
      for (const field of lightLocationFields) details[field] = el(field).value.trim();
      details.timing = el('timing').value.trim();
      details.maintainer = el('provider').value;
      if (draft && providerConfirmed) fields.confirm_streetlight_maintainer_for_location = true;
    } else if (roads) {
      for (const field of stretchFields) details[field] = el(field).value.trim();
      details.authority = el('provider').value;
      if (draft && providerConfirmed) fields.confirm_road_authority_for_stretch = true;
    } else {
      details.timing = el('timing').value.trim();
      details.provider = el('provider').value;
    }
    if (category === 'water' && draft && providerConfirmed) fields.confirm_water_provider_for_location = true;
    if (category === 'electricity') {
      details.immediate_hazard = el('hazard-flag').checked;
      if (draft && providerConfirmed) fields.confirm_electricity_provider_for_location = true;
    }
    if (approve && garbage && needsDrainChoice() && details.drain_intent !== 'waste_removal') {
      el('message').textContent = details.drain_intent === 'drain_clearance'
        ? 'Drain clearance belongs in Drainage and Sewerage.'
        : 'Choose whether you want waste removed from the site or the blocked drain cleared.';
      return;
    }
    if (approve && (garbage || drainage) && !details.site) {
      el('message').textContent = drainage
        ? 'Add a named junction, landmark, or affected stretch.'
        : 'Add a named collection point, landmark, or street segment.';
      return;
    }
    if (approve && lights && !(details.locator || (details.issue_type !== 'multiple_out' && details.pole_number))) {
      el('message').textContent = 'Identify the affected light or stretch with a named landmark, junction, or usable pole number.';
      return;
    }
    if (approve && (!(roads ? details.stretch : fields.locality) || !details.issue_type || !details.summary || !details.symptoms)) {
      el('message').textContent = roads
        ? 'Add the affected stretch, choose the defect, and complete the summary and observations.'
        : 'Add a locality or address, choose the issue, and complete the summary and observations.';
      return;
    }
    return editRequest(async active => {
      const path = draft ? '/' + encodeURIComponent(draft.id) : '';
      if (draft) fields.expected_updated_at = draft.updated_at;
      const saved = await request(active, path, draft ? 'PATCH' : 'POST', fields);
      if (session !== active) return;
      resetEditor(saved);
      el('message').textContent = 'Draft saved.';
      reload();
      if (approve) {
        const reviewed = await request(active, '/' + saved.id + '/' + category + '/review', 'POST', {
          expected_updated_at: saved.updated_at, confirm_review: true, confirm_location: true
        });
        if (session !== active) return;
        resetEditor(reviewed);
        el('message').textContent = 'Complaint approved.';
      }
      if (draft[category + '_reviewed_at']) await loadHandoff(active);
    });
  }

  async function loadHandoff(active) {
    const version = editorVersion;
    const data = await request(active, '/' + encodeURIComponent(draft.id) +
      '/' + category + '/handoff?expected_updated_at=' + encodeURIComponent(draft.updated_at));
    if (session !== active || version !== editorVersion) return null;
    el('copy-text').value = data.complaint;
    el('routing').textContent = data.guidance;
    el('channel').textContent = municipalHandoffs.includes(category) ? data.channel_label : data.channel_label ? 'Open TGSPDCL ' + data.channel_label : 'Open official channel';
    el('care').replaceChildren();
    if (data.customer_care) {
      const phone = document.createElement('button');
      phone.type = 'button';
      phone.className = 'btn btn-secondary';
      phone.textContent = 'Call ' + data.customer_care;
      phone.addEventListener('click', () => handoff('phone'));
      el('care').append(phone);
    }
    show('channel', !!data.portal_url);
    show('handoff', true);
    return data;
  }

  function handoff(action) {
    return editRequest(async active => {
      clearHandoff();
      const data = await loadHandoff(active);
      if (!data) return;
      const destination = action === 'phone' ? (data.customer_care && 'tel:' + data.customer_care) : data.portal_url;
      if (action !== 'copy' && destination) {
        const link = document.createElement('a');
        link.href = destination;
        link.rel = 'noopener noreferrer';
        link.referrerPolicy = 'no-referrer';
        link.click();
      } else if (action === 'copy') {
        try {
          await navigator.clipboard.writeText(data.complaint);
          if (active === session) el('message').textContent = 'Complaint copied.';
        } catch {
          if (active !== session) return;
          el('copy-text').select();
          el('message').textContent = 'Use your device’s Copy command for the selected complaint.';
        }
      }
    });
  }

  function init() {
    el('login').addEventListener('click', () => HYBO.openAuthModal('login', 'citizen'));
    el('form').addEventListener('submit', previewDraft);
    el('form').addEventListener('input', event => {
      if (category) invalidateReview(event);
      else {
        ++editorVersion;
        updateHazard();
      }
      el('category-hint').textContent = '';
      preview = null;
      show('preview', false);
      el('description').setCustomValidity('');
      el('message').textContent = '';
    });
    el('general').addEventListener('click', () => {
      ++editorVersion;
      setCategory(null);
      el('message').textContent = 'Preview and save to keep this as a general draft.';
    });
    el('use-district').addEventListener('click', applyDistrict);
    el('suggest').addEventListener('click', suggestCategory);
    el('category').addEventListener('change', () => {
      ++editorVersion;
      el('category-hint').textContent = '';
      displayCategoryChoice();
    });
    el('prepare').addEventListener('click', () => prepare(el('category').value));
    el('review-fields').addEventListener('input', event => {
      if (event.target === el('confirm')) {
        ++editorVersion;
        el('approve').disabled = !el('confirm').checked;
      } else {
        invalidateReview(event);
      }
    });
    el('save-details').addEventListener('click', () => saveDetails(false));
    el('approve').addEventListener('click', () => saveDetails(true));
    el('copy').addEventListener('click', () => handoff('copy'));
    el('channel').addEventListener('click', () => handoff('portal'));
    el('save').addEventListener('click', save);
    el('reload').addEventListener('click', reload);
    el('new').addEventListener('click', () => resetEditor());
  }

  return { init, syncSession, reload, useDistrict };
})();
