import test from 'node:test';
import assert from 'node:assert/strict';
import {normalize,blank,completion} from './model.mjs';
test('validates saved data and derives completion',()=>{assert.deepEqual(normalize(null),blank());const state=normalize({name:'Demo',notes:'Idea',tasks:[{id:'a',text:'Task',done:true},{id:'b',text:'Next',done:false},null]});assert.equal(state.tasks.length,2);assert.deepEqual(completion(state.tasks),{done:1,total:2,percent:50});assert.equal(completion([]).percent,0);});
