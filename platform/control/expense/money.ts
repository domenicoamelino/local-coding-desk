export function cents(raw:string) {
  if(!/^\d{1,7}(\.\d{1,2})?$/.test(raw)) throw Error('Enter an amount with at most two decimals')
  const [whole,fraction='']=raw.split('.')
  const n=Number(whole)*100+Number(fraction.padEnd(2,'0'))
  if(n<=0||n>100000000) throw Error('Enter a positive amount up to one million')
  return n
}
