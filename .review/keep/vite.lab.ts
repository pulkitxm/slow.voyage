import base from '../vite.config.ts'
export default { ...base, root: process.cwd(), cacheDir: 'node_modules/.vite-lab', server: { host: '127.0.0.1', port: 3011, strictPort: true, hmr: false, watch: { ignored: ['**'] } } }
