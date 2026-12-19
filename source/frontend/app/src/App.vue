<script>
import { isLoggedIn } from "./api/request";

export default {
  onLaunch: function () {
    // 启动时校验登录态：未登录跳登录页（H5 优先）
    const pages = getCurrentPages();
    let route = pages.length ? pages[pages.length - 1].route : "";
    // #ifdef H5
    // H5 首屏直接打开某页时 getCurrentPages() 可能为空，改用真实 hash 判断，
    // 否则直接访问 /pages/admin/login 会被误判为"未登录且非登录页"而跳回用户登录页
    if (typeof window !== "undefined" && window.location.hash) {
      route = window.location.hash;
    }
    // #endif
    const isAuthPage = /login|register/.test(route);
    if (!isLoggedIn() && !isAuthPage) {
      // 延迟到首屏渲染后再跳转，避免 tab 页报错
      setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 100);
    }
  },
  onShow: function () {},
  onHide: function () {},
};
</script>

<style>
/* 全局基础样式（家庭生活助手 · 设计系统 v2） */
page {
  background-color: #F7F5F1;
  color: #2F3A33;
  font-size: 28rpx;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue",
    "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
}
button::after { border: none; }
/* 统一原生导航栏标题字重
   2026-12-19 顶栏统一：globalStyle 由深绿底白字(#486653) 改为奶白底(#F7F5F1)+深色字，
   与首页自定义顶区（无绿压头）一致；H5 端再把标题字色收到墨绿 #2F3A33 */
uni-page-head .uni-page-head-hd,
uni-page-head .uni-page-head-bd { font-weight: 600; }
/* #ifdef H5 */
uni-page-head .uni-page-head { color: #2F3A33 !important; }
/* #endif */
/* H5 端使用自定义 tabbar（胶囊选中态），需隐藏 uni-app 原生 tabbar；
   小程序/App 端 custom:true 会自动隐藏，故仅 H5 生效 */
/* #ifdef H5 */
uni-tabbar, .uni-tabbar { display: none !important; }
/* #endif */
</style>
