const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const fields={};
function element(id){
    return {id,handlers:{},maxLength:254,value:'',type:'text',
        addEventListener(name,fn){this.handlers[name]=fn},
        querySelectorAll(q){return q==='input[type=password]'?[fields.accountPassword]:[]},
        replaceWith(el){this.wrap=el},append(input,btn){input.button=btn},
        setAttribute(){},focus(){},dispatchEvent(){},setCustomValidity(){},
        setRangeText(value,a,b){this.value=this.value.slice(0,a)+value+this.value.slice(b)}
    };
}
fields.accountPassword=element('accountPassword');
fields.accountPassword.type='password';
const document={getElementById:id=>fields[id]??=element(id),createElement:element};
vm.runInNewContext(fs.readFileSync(__dirname+'/static/js/account.js','utf8'),
    {document,Event,clearTimeout,location:{hash:''}});
for(const input of [fields.accountIdentity,fields.accountEmail]){
    input.value='adgmail.com';
    input.selectionStart=input.selectionEnd=2;
    input.button.handlers.click();
    assert.equal(input.value,'ad@gmail.com');
    input.value='adXgmail.com';
    input.selectionEnd=3;
    let prevented=false;
    const event={key:'q',code:'KeyQ',getModifierState:()=>false,ctrlKey:true,altKey:true,preventDefault(){prevented=true}};
    input.handlers.keydown(event);
    assert.equal(input.value,'ad@gmail.com');
    assert(prevented);
    prevented=false;
    input.handlers.keydown({...event,key:'@'});
    assert(!prevented);
}
fields.accountPassword.button.handlers.click();
assert.equal(fields.accountPassword.type,'text');
fields.accountModal.handlers.close();
assert.equal(fields.accountPassword.type,'password');
console.log('İki alanda @ ekleme, Ctrl+Alt+Q, doğal @ ve parola görünürlüğü geçti.');

