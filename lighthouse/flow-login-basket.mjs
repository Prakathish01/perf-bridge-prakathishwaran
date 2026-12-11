import fs from 'node:fs';
import puppeteer from 'puppeteer';
import {startFlow} from 'lighthouse';

const BASE = process.env.ESHOP_URL || 'https://localhost:5001';
const USER = process.env.ESHOP_USER;
const PASS = process.env.ESHOP_PASSWORD;
if (!USER || !PASS) {
  throw new Error('ESHOP_USER and ESHOP_PASSWORD environment variables must be set.');
}

const browser = await puppeteer.launch({
  headless: true,
  ...(process.env.PUPPETEER_EXECUTABLE_PATH ? {executablePath: process.env.PUPPETEER_EXECUTABLE_PATH} : {}),
  acceptInsecureCerts: true,
  args: ['--no-sandbox', '--ignore-certificate-errors']
});
const page = await browser.newPage();
await page.setViewport({width: 1350, height: 940});

const flow = await startFlow(page, {
  name: 'eShopOnWeb: log in and add to basket',
  configContext: {
    settingsOverrides: {formFactor: 'desktop', screenEmulation: {disabled: true}}
  }
});

console.log('1/4 Navigating home...');
await flow.navigate(`${BASE}/`, {name: 'Home (cold load)'});

console.log('2/4 Starting timespan: log in and add item...');
await flow.startTimespan({name: 'Log in and add an item'});
await Promise.all([
  page.waitForNavigation({waitUntil: 'domcontentloaded'}),
  page.click('a[href*="/Account/Login"]')
]);
await page.waitForSelector('#Input_Email');
await page.type('#Input_Email', USER);
await page.type('#Input_Password', PASS);
await Promise.all([
  page.waitForNavigation({waitUntil: 'domcontentloaded'}),
  page.click('button[type="submit"].btn-default')
]);
await page.waitForSelector('input.esh-catalog-button');
await Promise.all([
  page.waitForNavigation({waitUntil: 'domcontentloaded'}),
  page.click('input.esh-catalog-button')
]);
await flow.endTimespan();

console.log('3/4 Snapshotting basket page...');
await flow.snapshot({name: 'Basket page'});

fs.mkdirSync('runs', {recursive: true});
const html = await flow.generateReport();
const json = JSON.stringify(await flow.createFlowResult(), null, 2);
fs.writeFileSync('runs/flow-login-basket.html', html);
fs.writeFileSync('runs/flow-login-basket.json', json);
await browser.close();
console.log('Saved lighthouse/runs/flow-login-basket.html and flow-login-basket.json');
