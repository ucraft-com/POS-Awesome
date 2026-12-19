/** Render the actual Retail components without requiring a Frappe database. */
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { writeFile, readFile, unlink, mkdir } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import process from "node:process";
import { fileURLToPath } from "node:url";
import { createServer } from "vite";
import vue from "@vitejs/plugin-vue";
import { chromium } from "@playwright/test";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const name = `.retail-check-${randomUUID()}`;
const htmlPath = path.join(root, `${name}.html`);
const vuePath = path.join(root, `${name}.vue`);
async function checkDiscountFocus(page, template) {
	const kind = template === 'Classic' ? 'invoice' : template.endsWith('Retail') ? 'retail' : 'counter';
	for (const percent of [1, 0]) {
		await page.evaluate(value => window.__retailCheck.setProfile({ posa_use_percentage_discount: value }), percent);
		const input = page.locator('input[name="pos-' + kind + '-additional-discount' + (percent ? '-percent' : '') + '"]');
		await input.click({ timeout: 5000 });
		await input.waitFor();
		const field = input.locator('xpath=ancestor::*[contains(concat(" ", normalize-space(@class), " "), " v-field ")]');
		await field.locator('input:focus').waitFor({ timeout: 3000 });
		const state = await field.evaluate(el => {
			const editor = getComputedStyle(el.querySelector('input'));
			const ring = getComputedStyle(el, '::after');
			const outline = getComputedStyle(el.querySelector('.v-field__outline'));
			return {
				inner: [editor.outlineStyle, editor.boxShadow, editor.borderTopWidth],
				outer: getComputedStyle(el.closest('.v-input')).boxShadow,
				focus: el.classList.contains('v-field--variant-outlined')
					? outline.getPropertyValue('--v-field-border-width').trim()
					: ring.borderTopWidth,
			};
		});
		assert.deepEqual(state, {inner: ['none', 'none', '0px'], outer: 'none', focus: '2px'}, template);
		await input.blur();
	}
}

const output = path.join(tmpdir(), "posawesome-pr3167-layout");
let server;
let browser;

try {
	await mkdir(output, { recursive: true });
	await writeFile(htmlPath, `<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body data-route="posapp"><style>.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}</style><div id="app"></div>
<script>document.documentElement.dir=sessionStorage.getItem("retail-check-rtl")==="1"?"rtl":"ltr";window.__=s=>s;window.frappe={_:s=>s,datetime:{nowdate:()=>"2026-11-24",get_today:()=>"2026-11-24"},defaults:{get_user_default:()=>'',get_default:()=>''},db:{get_list:async()=>[],get_value:async()=>({message:{}})},session:{user:'cashier@example.com',user_fullname:'Test Cashier'},boot:{sysdefaults:{currency:'USD'},user:{desk_theme:'Light'}},utils:{is_rtl:()=>document.documentElement.dir==='rtl'},ui:{set_theme:()=>{}},call:async()=>({message:[]})};</script>
<script type="module">import {createApp} from 'vue';import {createPinia} from 'pinia';import App from './${name}.vue';import vuetify from '/src/posapp/plugins/vuetify.ts';import VueDatePicker from '@vuepic/vue-datepicker';import '@vuepic/vue-datepicker/dist/main.css';const app=createApp(App);app.config.globalProperties.__=window.__;app.config.globalProperties.frappe=window.frappe;app.config.globalProperties.$theme={isDark:false};vuetify.locale.current.value=document.documentElement.dir==='rtl'?'ar':'en';app.component('VueDatePicker',VueDatePicker);app.config.globalProperties.eventBus={on:()=>{},off:()=>{},emit:()=>{}};app.use(createPinia()).use(vuetify).mount('#app');</script></body></html>`);
	const invoiceSource = await readFile(path.join(root, 'src/posapp/components/pos/Invoice.vue'), 'utf8');
 const invoiceShellStyles = ['invoice-shell', 'invoice-main-card', 'dynamic-padding', 'invoice-sections', 'invoice-section-card', 'invoice-items-card', 'items-table-wrapper'].map(selector => invoiceSource.match(new RegExp('^\\.' + selector + ' \\{[^}]*\\}', 'm'))?.[0] || '').join('\n');
 await writeFile(vuePath, `<script setup>
import {computed,ref,onMounted,onBeforeUnmount,reactive} from 'vue';
import 'vuetify/styles';
import '/src/posapp/styles/theme.css';
import '/src/posapp/styles/retail.css';
import '/src/posapp/styles/retail-template.css';
import HealthStrip from '/src/posapp/components/pos/shell/CounterGridHealthStrip.vue';
import {useOfflineSyncStore} from '/src/posapp/stores/offlineSyncStore';
import Navbar from '/src/posapp/components/navbar/NavbarAppBar.vue';
import ItemHeader from '/src/posapp/components/pos/items/ItemHeader.vue';
import Filters from '/src/posapp/components/pos/items/RetailItemFilters.vue';
import ItemCard from '/src/posapp/components/pos/items/ItemCard.vue';
import Cart from '/src/posapp/components/pos/invoice/ItemsTable.vue';
import {useInvoiceItems} from '/src/posapp/composables/pos/invoice/useInvoiceItems';
import {useInvoiceStore} from '/src/posapp/stores/invoiceStore';
import Summary from '/src/posapp/components/pos/invoice/InvoiceSummary.vue';
import CardLayout from '/src/posapp/components/pos/invoice/InvoiceCardLayout.vue';
import CustomerSection from '/src/posapp/components/pos/invoice/InvoiceCustomerSection.vue';
import Posting from '/src/posapp/components/pos/invoice/PostingDateRow.vue';
import {useCustomersStore} from '/src/posapp/stores/customersStore';
import {workspaceCustomization} from '/src/posapp/composables/core/workspaceCustomization';
import Workspace from '/src/posapp/components/ui/WorkspaceCustomizer.vue';
import {useCheckoutPalette} from '/src/posapp/composables/core/useCheckoutPalette';
import {resolvePosUiTemplate} from '/src/posapp/utils/posUiTemplate.ts';
import {useUIStore} from '/src/posapp/stores/uiStore';
const customerStore=useCustomersStore();customerStore.searchCustomers=async()=>{};customerStore.queueSearch=async()=>{};customerStore.customers=[{name:'CUST-001',customer_name:'Walk-in Customer'}];customerStore.customersLoaded=true;customerStore.selectedCustomer='CUST-001';
const profile=reactive({posa_allow_sales_order:1,posa_allow_change_posting_date:1,posa_show_customer_balance:1,name:'Main POS',currency:'USD',posa_ui_template:'POS Awesome Retail',posa_allow_return:1,posa_allow_user_to_edit_additional_discount:1,posa_allow_print_draft_invoices:1,posa_enable_camera_scanning:1});
useCheckoutPalette(ref(profile));
useUIStore().posOpeningShift={name:'SHIFT-001'};
if(!localStorage.getItem('posawesome_selected_columns')) localStorage.setItem('posawesome_selected_columns',JSON.stringify(['price_list_rate']));
const {items_headers,loadColumnPreferences}=useInvoiceItems(ref('Invoice'));loadColumnPreferences();
const direction=document.documentElement.dir;const width=ref(innerWidth);const resize=()=>width.value=innerWidth;
onMounted(()=>addEventListener('resize',resize));onBeforeUnmount(()=>removeEventListener('resize',resize));
const retail=computed(()=>resolvePosUiTemplate(profile,width.value).effectiveTemplate==='POS Awesome Retail');
const invoiceStore=useInvoiceStore();
invoiceStore.setItems([{item_code:'A',item_name:'Chocolate Cake',qty:2,rate:12,price_list_rate:12,discount_percentage:0,discount_amount:0,amount:24,actual_qty:10,stock_uom:'Nos',uom:'Nos',item_uoms:[{uom:'Nos'},{uom:'Box'}]},{item_code:'B',item_name:'Shirt XL',qty:1,rate:8,price_list_rate:8,discount_percentage:0,discount_amount:0,amount:8,actual_qty:2,stock_uom:'Nos',uom:'Nos',item_uoms:[{uom:'Nos'},{uom:'Box'}]}]);
const items=computed(()=>invoiceStore.items);
const catalog=items.value.map(item=>({...item}));
const sampleItems=items.value.map(item=>({...item}));
window.__retailCheck={sync:useOfflineSyncStore(),openCards:()=>workspaceCustomization.open("cards"),apply:()=>workspaceCustomization.apply(),cancel:()=>workspaceCustomization.cancel(),setProfile:(flags)=>Object.assign(profile,flags),setRows:(count)=>{invoiceStore.setItems(Array.from({length:count},(_,i)=>i<2?{...sampleItems[i]}:{...sampleItems[0],posa_row_id:'retail-'+i,item_code:'ITEM-'+i,item_name:'Product '+(i+1),qty:1,amount:12}));}};
window.__retailCheck.setRows(12);
const total=computed(()=>items.value.reduce((sum,item)=>sum+item.qty*item.rate,0));
const money=value=>Number(value||0).toFixed(2);const float=(value,p=2)=>Number(value||0).toFixed(p);
const plus=item=>{item.qty++;item.amount=item.qty*item.rate;};const minus=item=>{item.qty--;item.amount=item.qty*item.rate;};const remove=item=>invoiceStore.removeItemByRowId(item.posa_row_id);
const postingDate=ref('24-11-2026');const invoiceType=ref('Invoice');const discount=ref(0);const group=ref('ALL');const view=ref('card');const search=ref('');const qty=ref(1);const paid=ref(0);
</script>
<template><v-app><Navbar :pos-profile="profile" cashier-name="Test Cashier"/><v-main style="height:100dvh"><Workspace/>
<div style="height:100%;padding-top:6px"><div class="pos-main-container pos-main-container--desktop" :style="{direction}" :class="{'pos-main-container--retail':retail}">
<v-row class="dynamic-main-row" :class="{'retail-main-row':retail}">
<v-col class="dynamic-col--selector" cols="8"><div class="items-selector-shell"><v-card class="selection-card"><div class="dynamic-padding"><v-card class="selector-header-card"><ItemHeader variant="retail" :pos-profile="profile" v-model:search-input="search" v-model:qty-input="qty"/><Filters v-model="group" v-model:items-view="view" :items-group="['ALL','Food','Clothing']" :total-count="2" active-price-list="Standard Selling"/></v-card><v-card class="selector-results-card"><div class="sample-products"><ItemCard v-for="item in catalog" :key="item.item_code" variant="retail" :item="item" :pos-profile="profile" :cart-qty="items.find(row=>row.item_code===item.item_code)?.qty||0" :get-item-rate-info="()=>({})" :currency-symbol="()=>'$'" :format-currency="money" :format-number="float" :rate-precision="()=>2" @click="plus(items.find(row=>row.item_code===item.item_code))"/></div></v-card></div></v-card></div></v-col>
<v-col class="dynamic-col--invoice" cols="4"><div class="invoice-shell" :class="{'invoice-shell--retail':retail}"><v-card class="invoice-main-card"><div class="dynamic-padding"><div class="retail-sale-head"><div class="retail-sale-head__copy"><span class="retail-eyebrow">Current sale</span><strong class="retail-sale-head__number">New sale</strong></div><span class="retail-badge retail-badge--info">Saved as Sales Invoice</span></div><CardLayout class="invoice-sections" user="cashier" :profile="profile.name" :compact="retail" :enabled="['customer','posting','items']"><template #customer><v-card class="invoice-section-card"><CustomerSection :compact="retail" :pos_profile="profile" v-model="invoiceType"/></v-card></template><template #posting><v-card class="invoice-section-card"><Posting :compact="retail" :pos_profile="profile" v-model:posting_date_display="postingDate" :customer_balance="0" :format-currency="money"/></v-card></template><template #items><v-card class="invoice-section-card invoice-items-card"><div class="items-table-wrapper" :class="{'items-table-wrapper--retail':retail}"><Cart :presentation="retail?'retail':'classic'" :headers="items_headers" :pos_profile="profile" :format-currency="money" :format-float="float" :currency-symbol="()=>'$'" :is-number="()=>true" :is-negative="v=>v&lt;0" :add-one="plus" :subtract-one="minus" :remove-item="remove" :set-formated-qty="(item,field,v,force,value)=>{item[field]=Number(value);item.amount=item.qty*item.rate;}" :set-formated-currency="(item,field,v,force,event)=>item[field]=Number(event.target.value)" :calc-prices="item=>item.amount=item.qty*item.rate" :calc-uom="(item,uom)=>item.uom=uom" :set-serial-no="()=>{}" :set-batch-qty="()=>{}" :validate-due-date="()=>{}" :toggle-offer="()=>{}" :change-price-list-rate="()=>{}"/></div></v-card></template></CardLayout></div></v-card><Summary layout-user="cashier" :presentation="retail?'retail':profile.posa_ui_template==='POS Awesome Counter Grid'?'counter-grid':'classic'" :pos_profile="profile" :total_qty="3" v-model:additional_discount="discount" :total_items_discount_amount="0" :gross-total="total" :subtotal="total-discount" display-currency="USD" :format-float="float" :format-currency="money" :currency-symbol="()=>'$'" :is-number="()=>true" @show-payment="paid++"/><span hidden data-posting-date>{{postingDate}}</span><span hidden data-paid>{{paid}}</span></div></v-col>
</v-row>
<HealthStrip v-if="profile.posa_ui_template !== 'POS Awesome Counter Grid'" :layout="retail?'retail':'classic'" warehouse="Main warehouse" price-list="Standard Selling"/>
</div></div></v-main></v-app></template>
<style scoped>${invoiceShellStyles}
.dynamic-main-row{margin:0}.sample-products{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;padding:14px}.sample-products .retail-card{height:168px}.invoice-shell{min-width:0}body{margin:0}</style>`);
	server = await createServer({ configFile: false, root, plugins: [vue()], server: { host: "127.0.0.1", port: 0 } });
	await server.listen();
	const address = server.httpServer.address();
	browser = await chromium.launch({ headless: true, executablePath: process.env.POSA_CHROMIUM_PATH, ...(process.env.POSA_BROWSER_CHANNEL ? { channel: process.env.POSA_BROWSER_CHANNEL } : {}) });
	for (const [width, height, dark, rtl, customized] of [[1920, 914, false, false, true], [1440, 900, false, false], [1366, 768, true, true, true], [1100, 768, false, false], [1024, 768, false, false]]) {
		const page = await browser.newPage({ viewport: { width, height }, reducedMotion: "reduce" });
		const errors = [];
		page.on("pageerror", error => { errors.push(error.message); console.error("Browser error:",error.message); });
		page.on("console", message => {if(message.type()==="error")console.error(message.text());});
		await page.addInitScript(({ dark, rtl, customized }) => {
			localStorage.setItem("posawesome_theme_preference", dark ? "dark" : "light");
			sessionStorage.setItem("retail-check-rtl", rtl ? "1" : "0");
		if(customized) localStorage.setItem('posawesome:invoice-cards:v1:["cashier","Main POS"]',JSON.stringify([{id:"customer",width:6.25},{id:"posting",width:5.75},{id:"items",width:"full"}]));
		}, { dark, rtl, customized });
		await page.goto(`http://127.0.0.1:${address.port}/${name}.html`, {waitUntil:"domcontentloaded"});
		await page.locator('[data-testid="invoice-action-pay"]').waitFor({timeout:10000});
		await page.evaluate(() => document.fonts.ready);
		assert.deepEqual(errors, [], "component render errors");
		assert.equal(await page.title(), "POS Awesome");
		assert.equal(await page.locator(".rtl-app-bar").count(), rtl ? 1 : 0);
		assert.equal(await page.locator('[data-testid="retail-summary"]').count(), width >= 1100 ? 1 : 0);
		const verifyPalette = async (classic) => {
			const palette = await page.locator('.v-application').first().evaluate(el => {
				const css = getComputedStyle(el);
				return [
					css.getPropertyValue('--pos-action-pay').trim(),
					css.getPropertyValue('--pos-primary').trim(),
					css.getPropertyValue('--v-theme-primary').replaceAll(' ', ''),
				];
			});
			const primary = classic ? (dark ? '#75d6d0' : '#006d72') : (dark ? '#f78f1e' : '#15181c');
			const rgb = primary.slice(1).match(/../g).map(value => parseInt(value, 16)).join(',');
			assert.deepEqual(palette, [classic ? '#16784a' : '#f78f1e', primary, rgb]);
		};
		await verifyPalette(width < 1100);
		const strip = page.locator("footer.counter-grid-health--checkout");
		assert.equal(await strip.locator("button").count(), 5);
		assert.equal(await strip.locator(".counter-grid-health__template").textContent(), width >= 1100 ? "Retail" : "Classic");
		const bounds = await strip.boundingBox();
		const rowBounds = await page.locator(".dynamic-main-row").boundingBox();
		assert.ok(bounds.y >= rowBounds.y + rowBounds.height - 1, "Footer overlaps the cart");
		assert.ok(Math.abs(bounds.y + bounds.height - height) < 2, "Footer must sit at the bottom");
		await strip.locator("button").first().click();
		assert.ok(await page.evaluate(() => window.__retailCheck.sync.panelOpen));
		await page.evaluate(() => window.__retailCheck.sync.setPanelOpen(false));
		if (width === 1440 || dark) {
			await page.locator('.v-application').first().evaluate(el => el.classList.add('posapp'));
			for (const template of ['Classic', 'POS Awesome Counter Grid', 'POS Awesome Retail']) {
				await page.evaluate(value => window.__retailCheck.setProfile({ posa_ui_template: value }), template);
				await verifyPalette(template === 'Classic');
				await checkDiscountFocus(page, template);
			}
			await page.locator('.v-application').first().evaluate(el => el.classList.remove('posapp'));
			console.log('PASS amount and percentage focus across Classic, Counter Grid and Retail');
		}
		const overflow = await page.evaluate(() => ({ actual: document.documentElement.scrollWidth, expected: innerWidth }));
		if (overflow.actual > overflow.expected + 1) console.log(await page.evaluate(() => [...document.querySelectorAll("body *")].filter(el=>el.getBoundingClientRect().right>innerWidth+1).map(el=>({tag:el.tagName,cls:el.className,right:el.getBoundingClientRect().right})).slice(0,15)));
		assert.ok(overflow.actual <= overflow.expected + 1, JSON.stringify({ width, overflow }));
		if (width >= 1100) {
            await page.evaluate(()=>window.__retailCheck.setRows(0));
            const emptyCart=page.locator('.retail-inline-cart__empty');
            await emptyCart.waitFor();
            assert.equal(await emptyCart.getAttribute('role'),'status');
            assert.match(await emptyCart.innerText(),/Your cart is empty/);
            assert.match(await emptyCart.innerText(),/Scan a barcode or select an item to begin/);
            const emptyPosition=await emptyCart.boundingBox();
            const columnsPosition=await page.locator('.retail-inline-cart__columns').boundingBox();
            assert.ok(emptyPosition.y>=columnsPosition.y+columnsPosition.height-1,'Empty guidance belongs below column headers');
            await page.screenshot({path:path.join(output,width+'-empty-cart.png'),fullPage:true});
            await page.evaluate(()=>window.__retailCheck.setRows(12));
            await page.waitForFunction(()=>document.querySelectorAll('.posa-cart-item-row--retail').length===12);
            const customerLayout = await page.evaluate(() => {
                const input = document.querySelector('.customer-autocomplete input').getBoundingClientRect();
                const type = document.querySelector('.invoice-customer-section--compact > :nth-child(2)').getBoundingClientRect();
                return { inputWidth: input.width, inputBottom: input.bottom, typeTop: type.top };
            });
            assert.ok(customerLayout.inputWidth >= 90, JSON.stringify(customerLayout));
            assert.ok(customerLayout.typeTop >= customerLayout.inputBottom, 'Invoice type must be below customer');
            await page.getByRole('button', {name: 'Customer actions', exact: true}).click();
            assert.equal(await page.getByText('Edit customer', {exact: true}).count(), 1);
            await page.locator('.retail-sale-head__number').click();
            await page.getByText('Edit customer', {exact: true}).waitFor({state: 'hidden'});
            const density = await page.evaluate(() => {
                const panel=document.querySelector('.invoice-main-card').getBoundingClientRect();
                const rows=[...document.querySelectorAll('.posa-cart-item-row--retail')].map(row=>row.getBoundingClientRect());
                return { visible:rows.filter(row=>row.top>=panel.top && row.bottom<=panel.bottom).length, panel:panel.height, summary:document.querySelector('.retail-summary').getBoundingClientRect().height, row:rows[0].height };
            });
            console.log('Cart density', width, density);
            assert.ok(density.row <= 44, 'Normal Retail row must stay on one line');
            assert.ok(density.visible >= (width >= 1920 ? 6 : width >= 1440 ? 5 : 3), 'Too few visible cart rows: '+JSON.stringify({width,density}));
            await page.screenshot({path:path.join(output,width+'-density.png'),fullPage:true});
            if (customized) {
                await page.evaluate(()=>window.__retailCheck.openCards());
                const card=page.locator('[data-invoice-card="customer"]');
                const handle=page.locator('[aria-label="Resize card: Customer Details"]');
                await handle.waitFor();
                await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
                const original=await card.evaluate(el=>el.getBoundingClientRect().width);
                const gridRtl=await card.evaluate(el=>getComputedStyle(el.parentElement).direction==='rtl');
                assert.equal(gridRtl,rtl);
                await handle.press(gridRtl?'ArrowLeft':'ArrowRight');

                await page.waitForFunction(({original})=>Math.abs(document.querySelector('[data-invoice-card="customer"]').getBoundingClientRect().width-original-1)<0.2,{original});
                const box=await handle.boundingBox();
                await page.mouse.move(box.x+box.width/2,box.y+box.height/2);
                await page.mouse.down();
                await page.mouse.move(box.x+box.width/2+(rtl?-1:1),box.y+box.height/2);
                await page.mouse.up();
                await page.waitForFunction(({original})=>Math.abs(document.querySelector('[data-invoice-card="customer"]').getBoundingClientRect().width-original-2)<0.2,{original});
                await page.evaluate(()=>window.__retailCheck.apply());
                const saved=await page.evaluate(()=>JSON.parse(localStorage.getItem('posawesome:invoice-cards:v1:["cashier","Main POS"]')));
                assert.ok(saved.find(card=>card.id==='customer').width>6.25,'fractional resize was not persisted');
                await page.evaluate(()=>window.__retailCheck.openCards());
                await handle.press(rtl?'ArrowLeft':'ArrowRight');
                await page.evaluate(()=>window.__retailCheck.cancel());
                await page.waitForFunction(({original})=>Math.abs(document.querySelector('[data-invoice-card="customer"]').getBoundingClientRect().width-original-2)<0.2,{original});
                console.log('PASS one-pixel pointer/keyboard resize and Apply/Cancel',rtl?'RTL':'LTR');
            }

            await page.locator('.pos-date-picker input').click();
            await page.locator('.dp__cell_inner').filter({hasText:/^25$/}).first().click();
            assert.equal(await page.locator('[data-posting-date]').innerText(),'25-11-2026');
            await page.evaluate(()=>window.__retailCheck.setRows(2));
            await page.waitForFunction(()=>document.querySelectorAll('.posa-cart-item-row--retail').length===2);
			assert.equal(await page.locator(".retail-pay").evaluate(el=>getComputedStyle(el).backgroundColor), "rgb(247, 143, 30)");
			await page.locator('[data-testid="cart-row-A"] button[aria-label="Increase quantity"]').click();
			assert.match(await page.locator('.retail-totals__due-amount').innerText(), /44.00/);
			await page.locator('[data-testid="cart-row-B"] button[aria-label="Decrease quantity"]').click();
			assert.equal(await page.locator('[data-testid="cart-row-B"]').count(), 0);
			const input = page.locator('.retail-discount-input input');
			await input.fill("5");
			await input.blur();
			assert.match(await page.locator('.retail-totals__due-amount').innerText(), /31.00/);
			const row = page.locator('[data-testid="cart-row-A"]');
			assert.equal(await page.locator('.posa-cart-table').count(), 0, 'Retail must stay in cards');
			await row.locator('[aria-label="Edit rate"]').dispatchEvent('click');
			assert.equal(await row.locator('[data-column-key="rate"] input').count(), 0);
			await page.evaluate(() => window.__retailCheck.setProfile({
				posa_allow_user_to_edit_rate: 1, posa_allow_user_to_edit_item_discount: 1,
				posa_display_discount_percentage: 1, posa_display_discount_amount: 1,
			}));
			assert.ok(await row.evaluate(el => el.getBoundingClientRect().height) <= 44, 'Enabled optional fields must not inflate collapsed rows');
            await page.getByRole('button',{name:'Cart columns',exact:true}).click();
            await page.getByRole('checkbox',{name:'Show column: UOM',exact:true}).check();
            await page.getByRole('checkbox',{name:'Show column: Discount %',exact:true}).check();
            await page.getByRole('checkbox',{name:'Show column: Discount Amount',exact:true}).check();
            await page.evaluate(()=>window.__retailCheck.cancel());
            assert.equal(await row.locator('[data-column-key="uom"]').count(),0,'Cancel restores selected columns');
            await page.getByRole('button',{name:'Cart columns',exact:true}).click();
            for(const label of ['UOM','Discount %','Discount Amount']) await page.getByRole('checkbox',{name:'Show column: '+label,exact:true}).check();
            await page.evaluate(()=>window.__retailCheck.apply());
            const selected=await page.evaluate(()=>JSON.parse(localStorage.getItem('posawesome_selected_columns')));
            assert.ok(selected.includes('uom') && selected.includes('discount_percentage') && selected.includes('discount_amount'));
            assert.equal(await row.locator('[aria-label="More item options"]').count(),0);
            assert.ok(await row.evaluate(el=>el.getBoundingClientRect().height)<=44,'All selected columns stay on one line');
            assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Column overflow must stay inside the cart');
            await page.getByRole('button',{name:'Cart columns',exact:true}).click();
            await page.getByRole('button',{name:'Minimize editor',exact:true}).click();
            const qtyHeader=page.locator('.retail-inline-cart__columns [data-column-width-id="qty"]');
            const qtyResize=qtyHeader.locator('[data-column-width-key="qty"]');
            const initialWidth=await qtyHeader.evaluate(el=>el.getBoundingClientRect().width);
            await qtyResize.press(rtl?'ArrowLeft':'ArrowRight');
            assert.ok(Math.abs(await qtyHeader.evaluate(el=>el.getBoundingClientRect().width)-initialWidth-1)<0.2,'One-pixel column keyboard resizing');
            await qtyResize.scrollIntoViewIfNeeded();
            const resizeBox=await qtyResize.boundingBox();
            await page.mouse.move(resizeBox.x+resizeBox.width/2,resizeBox.y+resizeBox.height/2);
            await page.mouse.down();
            await page.mouse.move(resizeBox.x+resizeBox.width/2+(rtl?-1:1),resizeBox.y+resizeBox.height/2);
            await page.mouse.up();
            assert.ok(Math.abs(await qtyHeader.evaluate(el=>el.getBoundingClientRect().width)-initialWidth-2)<0.2,'One-pixel column pointer resizing');
            await page.evaluate(()=>window.__retailCheck.apply());
			await row.locator('[aria-label="Edit rate"]').click();
			await row.locator('[data-column-key="rate"] input').fill('14');
			await row.locator('[data-column-key="rate"] input').press('Enter');
			assert.match(await page.locator('.retail-totals__due-amount').innerText(), /37.00/);
			for (const [field, value] of [['discount_percentage', '10'], ['discount_amount', '2']]) {
				await row.locator(`[data-column-key="${field}"] [role="button"]`).click();
				await row.locator(`[data-column-key="${field}"] input`).fill(value);
				await row.locator(`[data-column-key="${field}"] input`).blur();
				assert.match(await row.locator(`[data-column-key="${field}"]`).innerText(), new RegExp(value));
			}
			await row.locator('[aria-label="Edit unit of measure"]').click();
			await page.getByRole('option', {name:'Box',exact:true}).click();
			assert.match(await row.locator('[data-column-key="uom"]').innerText(), /Box/);
			await page.screenshot({path: path.join(output, `${width}-inline-options.png`), fullPage: true});
			assert.ok(await row.evaluate(el => el.getBoundingClientRect().height) <= 44);
			await page.evaluate(() => window.__retailCheck.setProfile({
				posa_allow_user_to_edit_rate: '0', posa_allow_user_to_edit_item_discount: '0',
				posa_display_discount_percentage: '0', posa_display_discount_amount: '0',
			}));
			assert.equal(await row.locator('[data-column-key="discount_percentage"]').count(), 1);
			assert.equal(await row.locator('[data-column-key="discount_amount"]').count(), 1);
			assert.equal(await row.locator('[aria-label="Edit rate"]').getAttribute('aria-disabled'), 'true');
			console.log('PASS shared column visibility, Apply/Cancel, inline editing and profile permissions');
			if (width === 1920) {
				await page.reload({waitUntil:'domcontentloaded'});
				await page.locator('[data-testid="cart-row-A"]').waitFor();
				assert.equal(await page.locator('[data-testid="cart-row-A"] [data-column-key="discount_percentage"]').count(),1,'Column selection survives reload');
				assert.ok(Math.abs(await page.locator('.retail-inline-cart__columns [data-column-width-id="qty"]').evaluate(el=>el.getBoundingClientRect().width)-initialWidth-2)<0.2,'Column width survives reload');
			}
		}
		await page.locator('[data-testid="invoice-action-pay"]').click();
		assert.equal(await page.locator('[data-paid]').innerText(), "1");
		assert.deepEqual(errors, [], 'component errors after editing');
		await page.screenshot({ path: path.join(output, `${width}-${dark ? "dark" : "light"}-${rtl ? "rtl" : "ltr"}.png`), fullPage: true });
		console.log(`PASS ${width}x${height} ${dark ? "dark" : "light"} ${rtl ? "RTL" : "LTR"}: brand, overflow, cart, discounts, payment`);
		if (width === 1024) {
			await page.setViewportSize({width:390,height:810});
			assert.ok(await strip.evaluate(el => el.scrollWidth > el.clientWidth && el.clientWidth <= 390));
			await strip.locator('button').last().click();
			assert.ok(await page.evaluate(() => window.__retailCheck.sync.panelOpen));
		}
		await page.close();
	}
	console.log(`Screenshots: ${output}`);
} finally {
	await browser?.close();
	await server?.close();
	await Promise.all([htmlPath, vuePath].map(file => unlink(file).catch(error => { if (error.code !== "ENOENT") throw error; })));
}
