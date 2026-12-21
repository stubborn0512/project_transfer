/**
 * 全局配置：后端地址·三环境方案【M3 多端兼容 + 本轮安全加固】
 *
 * ┌──────────┬────────────────────────────┬──────────────────────────────┐
 * │ 环境      │ 地址                        │ 使用场景                      │
 * ├──────────┼────────────────────────────┼──────────────────────────────┤
 * │ dev      │ http://localhost:5000      │ H5 浏览器本地开发调试          │
 * │ lan      │ http://<电脑局域网IP>:5000 │ Android 真机 / 微信小程序联调  │
 * │ prod     │ https://<正式域名>          │ 毕设演示/正式部署（部署后填写） │
 * └──────────┴────────────────────────────┴──────────────────────────────┘
 *
 * 配置来源（不再硬编码个人 IP / 占位域名）：
 * - 复制 .env.example 为 .env，填写 VITE_LAN_HOST / VITE_PROD_API / VITE_DEFAULT_MODE
 * - 构建期守卫：lan 构建缺 VITE_LAN_HOST、prod 构建缺真实域名均直接报错拦截（见 vite.config.js）
 * - .env 不入库（.gitignore 已排除）
 *
 * 注意：真机局域网联调要求手机与电脑在同一 WiFi，且后端已监听 0.0.0.0:5000
 */

// ↓↓↓ 三环境配置统一从 .env 读取（VITE_ 前缀，构建时注入） ↓↓↓
const LAN_HOST = import.meta.env.VITE_LAN_HOST || ""; // 电脑局域网 IP:端口
const PROD_API = import.meta.env.VITE_PROD_API || ""; // 正式部署后端地址
const DEV_API = import.meta.env.VITE_DEV_API || "http://localhost:5000"; // 可选：H5 开发联调指向隔离测试后端
const DEFAULT_MODE = import.meta.env.VITE_DEFAULT_MODE || "lan"; // lan|prod

// 配置完整性守卫：防止带占位/缺失配置构建出不可用产物
if (DEFAULT_MODE === "lan" && !LAN_HOST) {
  throw new Error("LAN 联调构建缺少 VITE_LAN_HOST，请复制 .env.example 为 .env 并填写电脑局域网 IP");
}
if (DEFAULT_MODE === "prod" && (!PROD_API || PROD_API.includes("your-domain.example.com"))) {
  throw new Error("生产构建(VITE_DEFAULT_MODE=prod)必须配置 VITE_PROD_API 为真实域名");
}

const ENV_API = {
  dev: DEV_API,
  lan: `http://${LAN_HOST}`,
  prod: PROD_API.replace(/\/api\/v1$/, ""),
};

let mode = DEFAULT_MODE;

// #ifdef H5
// H5：开发服务器自动走本地，打包产物按 DEFAULT_MODE
mode = process.env.NODE_ENV === "development" ? "dev" : DEFAULT_MODE;
// #endif

const apiBase = ENV_API[mode] || ENV_API.lan;

export default {
  MODE: mode,
  BASE_URL: `${apiBase}/api/v1`,
  UPLOAD_PREFIX: apiBase,
};
