import {test} from 'node:test'
import {strict as assert} from 'node:assert'
import {cents} from './money'
test('integer cents',()=>{assert.equal(cents('9.9'),990);assert.equal(cents('0.01'),1)})
test('invalid amounts',()=>{for(const x of ['0','-1','1.999','abc'])assert.throws(()=>cents(x))})
