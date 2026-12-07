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
