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

function makeTraceId() {
  return `${Date.now().toString(16)}-${Math.random().toString(16).slice(2, 10)}`;
}

/** 开发排障：控制台输出失败接口、状态码、响应体与 trace_id（不记录 Token） */
function logApiFailure(fullUrl, method, status, body) {
  if (typeof console === "undefined" || !console.error) return;
  console.error(`[API失败] ${method} ${fullUrl}`, {
    status,
    code: body && body.code,
    message: body && body.message,
    trace_id: body && body.trace_id,
    response: body,
  });
}

function asError(body, status, fullUrl, method) {
  const err = body && typeof body === "object" ? body : { message: String(body || "请求失败") };
  err.statusCode = status;
  err.url = fullUrl;
  err.method = method;
  err.trace_id = body && body.trace_id;
  return err;
}

export function request(options) {
  const { url, method = "GET", data, silent = false } = options;
  const fullUrl = config.BASE_URL + url;
  const traceId = makeTraceId();
  return new Promise((resolve, reject) => {
    uni.request({
      url: fullUrl,
      method,
      data,
      timeout: 15000,
      header: {
        "Content-Type": "application/json",
        "X-Trace-Id": traceId,
        Authorization: getToken() ? `Bearer ${getToken()}` : "",
      },
      success: (res) => {
        const body = res.data || {};
        if (res.statusCode >= 200 && res.statusCode < 300 && body.code === 0) {
          resolve(body.data);
          return;
        }
        logApiFailure(fullUrl, method, res.statusCode, body);
        const err = asError(body, res.statusCode, fullUrl, method);
        if (res.statusCode === 401 || body.code === 2001 || body.code === 2002) {
          clearAuth();
          if (!silent) {
            uni.showToast({ title: body.message || "请先登录", icon: "none" });
            setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 800);
          }
        } else if (!silent) {
          uni.showToast({ title: body.message || "请求失败", icon: "none" });
        }
        reject(err);
      },
      fail: (raw) => {
        logApiFailure(fullUrl, method, 0, raw);
        if (!silent) {
          uni.showToast({ title: "网络异常，请确认后端服务已启动", icon: "none" });
        }
        reject(asError(raw, 0, fullUrl, method));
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

// #ifdef H5
async function uploadBrowserFile(url, file, name) {
  const fullUrl = config.BASE_URL + url;
  const form = new FormData();
  form.append(name, file, file.name);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);
  try {
    const res = await fetch(fullUrl, {
      method: "POST", body: form, signal: controller.signal,
      headers: { Authorization: getToken() ? `Bearer ${getToken()}` : "" },
    });
    const body = await res.json();
    if (res.ok && body.code === 0) return body.data;
    logApiFailure(fullUrl, "POST", res.status, body);
    if (res.status === 401 || body.code === 2001 || body.code === 2002) {
      clearAuth();
      uni.showToast({ title: body.message || "请先登录", icon: "none" });
      setTimeout(() => uni.reLaunch({ url: "/pages/login/login" }), 800);
    } else {
      uni.showToast({ title: body.message || "上传失败", icon: "none" });
    }
    throw asError(body, res.status, fullUrl, "POST");
  } finally {
    clearTimeout(timer);
  }
}
// #endif

/** 文件上传（multipart） */
export function uploadFile(url, filePath, name = "file") {
  // #ifdef H5
  // 浏览器文件输入返回 File，不能当作 uni.uploadFile 的本地路径使用。
  if (typeof File !== "undefined" && filePath instanceof File) {
    return uploadBrowserFile(url, filePath, name);
  }
  // #endif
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
