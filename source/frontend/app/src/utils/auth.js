/**
 * 管理端角色守卫：非管理员访问管理页时退回管理端登录页。
 * 仅做前端体验层拦截，真正的权限控制仍在后端接口（403）。
 */
import { getUser, isLoggedIn } from "../api/request";

export function ensureAdmin() {
  const user = getUser();
  if (!isLoggedIn() || !user || user.role !== "ADMIN") {
    uni.showToast({ title: "请使用管理员账号登录", icon: "none" });
    setTimeout(() => uni.reLaunch({ url: "/pages/admin/login" }), 600);
    return false;
  }
  return true;
}

/**
 * 用户端角色守卫：管理员进入普通用户页面时直接引导回管理控制台【设计裁决】。
 * 管理员没有家庭空间，禁止进入物品/待办/提醒/AI 等家庭业务页面。
 */
export function ensureUser() {
  if (!isLoggedIn()) {
    uni.reLaunch({ url: "/pages/login/login" });
    return false;
  }
  const user = getUser();
  if (user && user.role === "ADMIN") {
    uni.showToast({ title: "管理员请使用管理控制台", icon: "none" });
    setTimeout(() => uni.reLaunch({ url: "/pages/admin/dashboard" }), 600);
    return false;
  }
  return true;
}
