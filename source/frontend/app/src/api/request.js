/**
 * 请求封装：统一响应信封 {code,message,data,trace_id}、JWT 自动携带、401 跳登录。
 */
import config from "../config";

const TOKEN_KEY = "access_token";
const USER_KEY = "user_info";

export function getToken() {
  return uni.getStorageSync(TOKEN_KEY) || "";
}

export function setToken(token) {
  uni.setStorageSync(TOKEN_KEY, token);
}

export function saveUser(user) {
  uni.setStorageSync(USER_KEY, JSON.stringify(user));
}

export function getUser() {
  try {
    return JSON.parse(uni.getStorageSync(USER_KEY) || "null");
  } catch (e) {
    return null;
  }
}

export function clearAuth() {
  uni.removeStorageSync(TOKEN_KEY);
  uni.removeStorageSync(USER_KEY);
}

export function isLoggedIn() {
  return !!getToken();
}

export function request(options) {
  const { url, method = "GET", data, silent = false } = options;
  return new Promise((resolve, reject) => {
    uni.request({
      url: config.BASE_URL + url,
      method,
      data,
      timeout: 15000,
      header: {
        "Content-Type": "application/json",
        Authorization: getToken() ? `Bearer ${getToken()}` : "",
      },
      success: (res) => {
        const body = res.data || {};
        if (res.statusCode >= 200 && res.statusCode < 300 && body.code === 0) {
          resolve(body.data);
        } else if (res.statusCode === 401 || body.code === 2001 || body.code === 2002) {
          clearAuth();
          if (!silent) {
            uni.showToast({ title: body.message || "请先登录", icon: "none" });
            setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 800);
          }
          reject(body);
        } else {
          if (!silent) {
            uni.showToast({ title: body.message || "请求失败", icon: "none" });
          }
          reject(body);
        }
      },
      fail: (err) => {
        if (!silent) {
          uni.showToast({ title: "网络异常，请确认后端服务已启动", icon: "none" });
        }
        reject(err);
      },
    });
  });
}

export function get(url, params) {
  const query = params
    ? "?" +
      Object.entries(params)
        .filter(([, v]) => v !== undefined && v !== null && v !== "")
        .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
        .join("&")
    : "";
  return request({ url: url + query });
}

export function post(url, data) {
  return request({ url, method: "POST", data });
}

export function patch(url, data) {
  return request({ url, method: "PATCH", data });
}

export function del(url, data) {
  return request({ url, method: "DELETE", data });
}

/** 文件上传（multipart） */
export function uploadFile(url, filePath, name = "file") {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: config.BASE_URL + url,
      filePath,
      name,
      header: { Authorization: getToken() ? `Bearer ${getToken()}` : "" },
      success: (res) => {
        try {
          const body = JSON.parse(res.data);
          if (body.code === 0) resolve(body.data);
          else {
            uni.showToast({ title: body.message || "上传失败", icon: "none" });
            reject(body);
          }
        } catch (e) {
          reject(e);
        }
      },
      fail: reject,
    });
  });
}
