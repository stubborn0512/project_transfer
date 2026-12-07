/** 工具函数：日期、金额、枚举文案 */
export function formatDate(iso, withTime = false) {
  if (!iso) return "";
  const d = new Date(iso);
  if (isNaN(d.getTime())) return iso;
  const pad = (n) => String(n).padStart(2, "0");
  const base = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  if (!withTime) return base;
  return `${base} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function formatMoney(amount) {
  if (amount === null || amount === undefined) return "";
  return `¥${Number(amount).toFixed(2)}`;
}

export const TODO_STATUS_TEXT = {
  PENDING: "待处理",
  IN_PROGRESS: "进行中",
  COMPLETED: "已完成",
  CANCELLED: "已取消",
};

export const PRIORITY_TEXT = {
  LOW: "低",
  MEDIUM: "中",
  HIGH: "高",
  URGENT: "紧急",
};

export const PRIORITY_CLASS = {
  LOW: "plain",
  MEDIUM: "",
  HIGH: "warn",
  URGENT: "danger",
};

export const RECORD_TYPE_TEXT = {
  PURCHASE: "购买",
  REPAIR: "维修",
  REPLACEMENT: "更换",
  TODO_COMPLETE: "完成待办",
};

export const REMINDER_TYPE_TEXT = {
  TODO_DUE: "待办提醒",
  ITEM_EXPIRY: "有效期提醒",
  WARRANTY_EXPIRY: "保修提醒",
  CONSUMABLE_REPLACE: "耗材更换",
};

export const ITEM_STATUS_TEXT = {
  IN_USE: "使用中",
  IDLE: "闲置",
  REPAIRING: "维修中",
  EXPIRED: "已过期",
  DISCARDED: "已丢弃",
  LOST: "已遗失",
};

export const USER_STATUS_TEXT = {
  ACTIVE: "正常",
  DISABLED: "已禁用",
  PENDING: "待激活",
};
