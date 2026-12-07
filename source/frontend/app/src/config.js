/**
 * 全局配置：后端地址·三环境方案【M3 多端兼容】
 *
 * ┌──────────┬────────────────────────────┬──────────────────────────────┐
 * │ 环境      │ 地址                        │ 使用场景                      │
 * ├──────────┼────────────────────────────┼──────────────────────────────┤
 * │ dev      │ http://localhost:5000      │ H5 浏览器本地开发调试          │
 * │ lan      │ http://<电脑局域网IP>:5000 │ Android 真机 / 微信小程序联调  │
 * │ prod     │ https://<正式域名>          │ 毕设演示/正式部署（部署后填写） │
 * └──────────┴────────────────────────────┴──────────────────────────────┘
 *
 * 切换方式：
 * - H5 端自动判断：npm run dev:h5 → dev；构建产物 → lan
 * - App / 小程序端固定走 lan（真机无法访问 localhost，禁止用 127.0.0.1）
 * - 正式部署时把下方 PROD_API 改成真实域名，并将 DEFAULT_MODE 改为 "prod"
 *
 * 注意：真机局域网联调要求手机与电脑在同一 WiFi，且后端已监听 0.0.0.0:5000
 * （deploy/start_backend.bat 已满足）。
 */

// ↓↓↓ 部署时修改这两处 ↓↓↓
const LAN_HOST = "192.168.9.175:5000"; // 电脑局域网 IP:端口（ipconfig 查询 IPv4 地址）
const PROD_API = "https://your-domain.example.com/api/v1"; // 正式部署后端地址

const DEFAULT_MODE = "lan"; // 默认环境：真机联调

const ENV_API = {
  dev: "http://localhost:5000",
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
