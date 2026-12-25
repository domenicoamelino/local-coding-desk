// Dedicated offline browser sidecar. No access to the inference socket.
import net from 'node:net'
import {spawn} from 'node:child_process'
import {chmodSync} from 'node:fs'
const server=net.createServer(socket=>{
 const child=spawn(process.execPath,['/opt/kit/server.mjs'],{stdio:['pipe','pipe','inherit']})
 socket.on('error',()=>child.kill())
 child.stdin.on('error',()=>socket.destroy())
 socket.pipe(child.stdin)
 child.stdout.pipe(socket)
 child.on('exit',()=>socket.end())
 socket.on('close',()=>child.kill())
})
server.maxConnections=3
server.listen('/bridge/mcp.sock',()=>chmodSync('/bridge/mcp.sock',0o600))
