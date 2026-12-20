export function cents(raw:string) {
  if(!/^\d{1,7}(\.\d{1,2})?$/.test(raw)) throw Error('Enter an amount with at most two decimals')
  const [whole,fraction='']=raw.split('.')
  const n=Number(whole)*100+Number(fraction.padEnd(2,'0'))
  if(n<=0||n>100000000) throw Error('Enter a positive amount up to one million')
  return n
}

export function occurrences(raw:string):number {
  if(!/^(?:[1-9]|1[0-2])$/.test(raw)) throw Error('Enter occurrences between 1 and 12')
  return Number(raw)
}

export function lastDateMessage(day:string):string {
  return 'Last occurrence: ' + day
}

export function rangeMessage(a:string,b:string):string {
  return 'From ' + a + ' to ' + b
}


export function expenseCountLabel(count: number): string {
  if (count === 1) {
    return "1 expense";
  }
  return `${count} expenses`;
}


export function centsLabel(count: number): string {
  return (count / 100).toFixed(2);
}
