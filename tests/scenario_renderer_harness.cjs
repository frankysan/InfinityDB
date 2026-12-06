const fs = require('fs');
const vm = require('vm');
const [renderer, input] = process.argv.slice(2);
class Node {
  constructor(tag='text', text='') {
    this.tag=tag;
    this._text=text;
    this.children=[];
    this.className='';
    this.dataset={};
    this.classList={add: (...names) => {
      this.className=[...new Set([...this.className.split(/\s+/).filter(Boolean), ...names])].join(' ');
    }};
  }
  prepend(...items){this.children.unshift(...items);}
  get childElementCount(){return this.children.filter(x=>x instanceof Node && x.tag!=='text').length;}
  querySelectorAll(selector){
    return selector.split(',').flatMap(branch=>{
      const [scope,...classes]=branch.trim().split(/\s*>\s*/);
      if(scope!==':scope'||classes.some(name=>!/^\.[\w-]+$/.test(name))) {
        throw new Error('Unsupported mock selector: '+selector);
      }
      return classes.reduce((nodes,name)=>nodes.flatMap(node=>node.children.filter(
        child=>child instanceof Node && child.className.split(' ').includes(name.slice(1))
      )),[this]);
    });
  }
  set textContent(value){this._text=String(value); this.children=[];}
  get textContent(){return this._text+this.children.map(x=>x instanceof Node?x.textContent:String(x)).join('');}
  setAttribute(name,value){this[name]=String(value);}
  append(...items){this.children.push(...items);}
  querySelector(){return this;}
}
const document={createElement:t=>new Node(t),createTextNode:t=>new Node('text',t)};
function appendMaintainedText(node,tokens,fallback){node.append(new Node('text',tokens?.map(t=>t.label||t.text||'').join('')||fallback||''));}
const context={document,appendMaintainedText,maintainedTextFragment:tokens=>{const n=new Node();appendMaintainedText(n,tokens,'');return n;},skillCategoryBadge:c=>new Node('text',c.name),ruleTag:name=>new Node('text',name),tableViewport:t=>t,Array,Set,Map,Number};
vm.createContext(context);
let code=fs.readFileSync(renderer,'utf8').replace(/^import .*;$/gm,'').replace(/export function /g,'function ');
vm.runInContext(code,context);
const data=JSON.parse(fs.readFileSync(input,'utf8'));
const skills=data.skills.map(skill=>context.rulesReferenceArticle(skill).textContent);
const uncitedSkills=data.skills.map(skill=>context.rulesReferenceArticle({...skill,citations:[]}).textContent);
const embeddedSkills=data.skills.map(skill=>context.rulesReferenceArticle(skill,{includeApplicability:false}).textContent);
const specialist=context.rulesReferenceArticle(data.specialist).textContent;
const embeddedSpecialist=context.rulesReferenceArticle(data.specialist,{includeApplicability:false}).textContent;
console.log(JSON.stringify({skills,uncitedSkills,embeddedSkills,specialist,embeddedSpecialist}));
