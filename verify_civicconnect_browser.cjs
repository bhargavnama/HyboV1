// Run against a disposable loopback demo. Requires Playwright and Chrome.
const assert = require('node:assert/strict');
const {randomUUID} = require('node:crypto');
const {chromium} = require('playwright');

async function verify(base) {
  const origin = new URL(base);
  assert.ok(['127.0.0.1', 'localhost', '[::1]'].includes(origin.hostname));
  const browser = await chromium.launch({channel: 'chrome'});
  try {
    const context = await browser.newContext({
      baseURL: origin.origin,
      viewport: {width: 1366, height: 900},
      permissions: ['clipboard-read', 'clipboard-write']
    });
    const options = await context.request.get('/api/auth/options');
    const {demo_accounts: demo} = await options.json();
    assert.ok(demo.citizen, 'Run this check on a disposable local demo.');
    const citizen = {email: randomUUID() + '@example.test', password: 'BrowserTest123'};
    const registration = await context.request.post('/api/auth/register-citizen', {
      data: {...citizen, full_name: 'Browser Test Citizen'}
    });
    assert.ok(registration.ok());
    const page = await context.newPage();
    const field = name => page.locator('#civic-' + name);
    const tab = name => page.locator('.nav-tab-btn[data-tab="' + name + '"]');
    const outagePortal = 'https://webportal.tgsouthernpower.org/NPC/';
    // Verify the outgoing request without depending on an external service.
    await page.route('**/*', route => {
      if (new URL(route.request().url()).origin === origin.origin) return route.continue();
      if (route.request().url() === outagePortal) return route.fulfill({contentType: 'text/plain', body: 'Public handoff'});
      return route.abort();
    });

    async function signIn(role, account) {
      await page.locator('#auth-role-' + role).click();
      await page.locator('#login-' + role + '-id').fill(account.email);
      await page.locator('#login-' + role + '-pass').fill(account.password);
      await page.locator('#form-' + role + '-login button').click();
      await page.getByRole('button', {name: 'Sign Out', exact: true}).waitFor();
    }
    async function suggest(text) {
      await field('description').fill(text);
      const response = page.waitForResponse(r => r.url().endsWith('/category/suggest'));
      await field('suggest').click();
      const result = await (await response).json();
      await field('category-hint').filter({hasText: result.guidance}).waitFor();
      return field('category').inputValue();
    }
    async function approve() {
      await field('confirm').check();
      await field('approve').click();
      await field('handoff').waitFor();
    }

    await page.goto('/');
    await page.locator('#district-hyderabad').click();
    await page.locator('#district-report').click();
    await signIn('citizen', citizen);
    await field('workspace').waitFor();
    assert.equal(await field('district_context').inputValue(), 'Hyderabad');
    for (const part of ['locality', 'city', 'state']) assert.equal(await field(part).inputValue(), '');
    assert.equal(await suggest('Garbage is blocking the drain'), '');
    assert.match(await field('category-hint').innerText(), /removed.*cleared/);
    await field('general-preview').click();
    await field('preview').waitFor();

    assert.equal(await suggest('Our power has been out since last night'), 'electricity');
    assert.equal(await field('structured').isVisible(), false);
    await field('prepare').click();
    await page.waitForFunction(() => document.querySelector('#civic-issue_type').value === 'outage');
    await field('summary').fill('Synthetic outage affecting neighbours');
    await field('locality').fill('Synthetic lane');
    await tab('citizen').click();
    await page.locator('#district-adilabad').click();
    await page.locator('#district-report').click();
    assert.equal(await field('district_context').inputValue(), 'Hyderabad');
    await field('use-district').click();
    assert.equal(await field('district_context').inputValue(), 'Adilabad');
    assert.equal(await field('summary').inputValue(), 'Synthetic outage affecting neighbours');
    await approve();
    assert.equal(await field('channel').isVisible(), false);
    await field('copy').click();
    await page.getByText('Complaint copied.', {exact: true}).waitFor();
    assert.match(await page.evaluate(() => navigator.clipboard.readText()), /Synthetic outage/);

    await field('provider').selectOption('tgspdcl');
    assert.equal(await field('handoff').isVisible(), false);
    await approve();
    const opening = page.waitForRequest(r => r.isNavigationRequest() && r.url() === outagePortal);
    await field('channel').click();
    const request = await opening;
    await page.waitForURL(outagePortal);
    assert.equal(request.postData(), null);
    assert.equal(request.method(), 'GET');
    assert.equal((await request.allHeaders()).referer, undefined);

    await page.goto('/');
    await tab('civicconnect').click();
    await field('list').getByRole('button').click();
    await field('handoff').waitFor();
    await field('description').fill('A deep pothole needs repair');
    await field('category').selectOption('roads');
    await field('prepare').click();
    await page.waitForFunction(() => document.querySelector('#civic-issue_type').value === 'pothole');
    await field('stretch').fill('Synthetic test junction');
    await field('save-details').click();
    await page.getByText('Draft saved.', {exact: true}).waitFor();

    await page.setViewportSize({width: 390, height: 844});
    await page.goto('/district/hyderabad');
    await page.locator('#district-report').waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.locator('#district-report').click();
    await field('workspace').waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.getByRole('button', {name: 'Sign Out', exact: true}).click();
    await field('login').click();
    await signIn('official', demo.official_verified);
    await tab('official').click();
    await tab('civicconnect').click();
    await field('gate').waitFor();
    assert.equal(await field('description').inputValue(), '');
    assert.equal(await field('list').getByRole('button').count(), 0);
    console.log('PASS map, sign-in, category confirmation, review, clipboard, handoff, mobile layout and account switch');
  } finally {
    await browser.close();
  }
}

verify(process.argv[2]).catch(error => {
  console.error(error);
  process.exitCode = 1;
});
