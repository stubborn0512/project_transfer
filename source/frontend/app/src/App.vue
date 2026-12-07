<script>
import { isLoggedIn } from "./api/request";

export default {
  onLaunch: function () {
    // 启动时校验登录态：未登录跳登录页（H5 优先）
    const pages = getCurrentPages();
    const route = pages.length ? pages[pages.length - 1].route : "";
    if (!isLoggedIn() && !route.includes("login") && !route.includes("register")) {
      // 延迟到首屏渲染后再跳转，避免 tab 页报错
      setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 100);
    }
  },
  onShow: function () {},
  onHide: function () {},
};
</script>

<style>
/* 全局基础样式（家庭生活助手 · 低饱和绿主题） */
page {
  background-color: #FAF8F3;
  color: #3A423C;
  font-size: 28rpx;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue",
    "Microsoft YaHei", sans-serif;
}
button::after { border: none; }
</style>
