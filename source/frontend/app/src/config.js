/**
 * 全局配置：后端地址（联调/演示时修改）。
 */
export default {
  // Flask 后端：真机访问用电脑局域网 IP（脚本 deploy/ 会自动改写）
  BASE_URL: "http://192.168.9.175:5000/api/v1",
  // 上传文件静态服务前缀
  UPLOAD_PREFIX: "http://192.168.9.175:5000",
};
