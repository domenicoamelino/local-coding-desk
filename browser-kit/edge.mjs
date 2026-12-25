import fs from 'node:fs'
import path from 'node:path'
export const edge=process.platform==='win32'&&['ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'].some(k=>fs.existsSync(path.join(process.env[k]||'', 'Microsoft/Edge/Application/msedge.exe')))
