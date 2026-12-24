const fs=require('fs'),vm=require('vm'),assert=require('assert');
class N{constructor(){this.children=[];this.textContent='';}append(...x){this.children.push(...x)}replaceChildren(){this.children=[]}}
const root=new N();const ctx={document:{createElement:()=>new N()},$:()=>root,URL};vm.createContext(ctx);vm.runInContext(fs.readFileSync(require('path').join(__dirname,'review.js'),'utf8'),ctx);
const c={rows:[{year:2019,population:1407745000,display:14.07745},{year:2020,population:1411100000,display:14.111}],divisor:1e8,display_unit:'亿人',axis_unit:'亿人',metadata:{},verification:{}};
function text(n){return n.textContent+' '+n.children.map(text).join(' ')}
ctx.renderReview(c,0);assert(text(root).includes('14.07745'));assert(text(root).includes('官方指标链接暂未提供'));assert(text(root).includes('暂无法验证'));
ctx.renderReview(c,1);assert(text(root).includes('14.111'));assert(!text(root).includes('14.07745'));
c.divisor=1;ctx.renderReview(c);assert(text(root).includes('无需换算，使用原始单位'));
console.log('Review UI: click synchronization, missing metadata/link, original-unit rendering passed');
