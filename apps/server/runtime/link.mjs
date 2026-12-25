import net from 'node:net'
const peer=net.createConnection('/bridge/mcp.sock')
process.stdin.pipe(peer).pipe(process.stdout)
peer.on('end',()=>process.exit(0))
