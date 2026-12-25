import {defineConfig} from '@playwright/test'
import {edge} from './edge.mjs'
export default defineConfig({testMatch:'browser.spec.mjs',workers:1,timeout:90000,use:{channel:edge?'msedge':undefined,launchOptions:{chromiumSandbox:true}}})
