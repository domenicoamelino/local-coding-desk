import {test} from 'node:test'
import {strict as assert} from 'node:assert'
import {cents, occurrences, lastDateMessage, rangeMessage} from './money'
test('integer cents',()=>{assert.equal(cents('9.9'),990);assert.equal(cents('0.01'),1)})
test('invalid amounts',()=>{for(const x of ['0','-1','1.999','abc','',' 2','1e1','2a'])assert.throws(()=>cents(x))})
test('occurrences parser',()=>{
  assert.equal(occurrences('1'),1)
  assert.equal(occurrences('12'),12)
  for(const x of ['0','13','01','1.5','',' 2','1e1','2a'])assert.throws(()=>occurrences(x))
})
test('range message',()=>{assert.equal(rangeMessage('2027-12-31','2028-02-29'),'From 2027-12-31 to 2028-02-29')})
test('last date message',()=>{assert.equal(lastDateMessage('2028-02-29'),'Last occurrence: 2028-02-29')})
test('amount boundaries',()=>{assert.equal(cents('1000000.00'),100000000);assert.throws(()=>cents('1000000.01'))})
test('zero cents boundary',()=>{assert.throws(()=>cents('0.00'))})
test('repeat upper boundary',()=>{assert.throws(()=>occurrences('13'))})


import { expenseCountLabel } from './money'

test('expenseCountLabel 0', () => {
  assert.equal(expenseCountLabel(0), '0 expenses')
})

test('expenseCountLabel 1', () => {
  assert.equal(expenseCountLabel(1), '1 expense')
})

test('expenseCountLabel 2', () => {
  assert.equal(expenseCountLabel(2), '2 expenses')
})


import { centsLabel } from './money'

test('centsLabel formatting', () => {
  assert.equal(centsLabel(0), '0.00')
  assert.equal(centsLabel(5), '0.05')
  assert.equal(centsLabel(123), '1.23')
})
