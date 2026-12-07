import { defineConfig } from 'vite'
import uni from '@dcloudio/vite-plugin-uni'

// 部署配置守卫【本轮安全加固】：
// - LAN_HOST / PROD_API / DEFAULT_MODE 统一从 .env（VITE_ 前缀）读取，不再硬编码个人 IP
// - 生产构建(DEFAULT_MODE=prod)若发现占位域名或缺失配置，构建期直接报错拦截
function deployEnvGuard() {
  return {
    name: 'deploy-env-guard',
    apply: 'build',
    configResolved() {
      const defaultMode = process.env.VITE_DEFAULT_MODE || 'lan'
      const lanHost = process.env.VITE_LAN_HOST || ''
      const prodApi = process.env.VITE_PROD_API || ''
      if (defaultMode === 'lan' && !lanHost) {
        throw new Error('[构建拦截] LAN 联调构建缺少 VITE_LAN_HOST，请复制 .env.example 为 .env 并填写电脑局域网 IP')
      }
      if (defaultMode === 'prod' && (!prodApi || prodApi.includes('your-domain.example.com'))) {
        throw new Error('[构建拦截] 生产构建(VITE_DEFAULT_MODE=prod)必须配置 VITE_PROD_API 为真实域名，禁止使用占位域名')
      }
    },
  }
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    uni(),
    deployEnvGuard(),
  ],
})
