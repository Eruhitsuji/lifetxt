// ---- Clock block: per-browser display settings (localStorage "desk-clock") ----
// Times are the workspace wall clock: a Date whose UTC fields read as that clock.
const DeskClock = (() => {
  "use strict";
  const copy = {
    en: {button: "Clock", title: "Clock display", close: "Close", note: "Settings are saved in this browser. Times use the workspace clock.",
      style: "Style", styles: {digital: "Digital", large: "Large digital", analog: "Analog"}, size: "Size", sizes: {s: "Small", m: "Medium", l: "Large", xl: "Extra large"},
      arrangement: "Time and date layout", arrangements: {auto: "Automatic", row: "Side by side", stack: "Date below", reverse: "Date above"},
      alignment: "Alignment", alignments: {auto: "Automatic", start: "Start", center: "Center", end: "End"},
      spacing: "Spacing", spacings: {auto: "Automatic", tight: "Tight", normal: "Normal", wide: "Wide"},
      faceFont: "Clock font", faceFonts: {auto: "Default", system: "System sans", mono: "Monospace", serif: "Serif"},
      faceWeight: "Clock weight", faceWeights: {auto: "Default", normal: "Normal", medium: "Medium", bold: "Bold"},
      colors: "Individual colors", colorNames: {hour: "Hours", minute: "Minutes", second: "Seconds", separator: "Separators", period: "AM/PM"}, colorDefault: "Use default color", dateBreak: "Date line breaks", breaks: {auto: "Wrap when needed", always: "Always break", never: "Keep on one line"}, breakHelp: "Use | for a space or line break, for example YYYY-MM-DD|ddd. Use [|] for a literal pipe.",
      tone: "Clock color", tones: {auto: "Default", accent: "Accent", green: "Green", amber: "Amber"},
      hour: "Hour format", hours: {"24": "24-hour", "12": "12-hour"}, seconds: "Show seconds", date: "Date format",
      timeGroup: "Time display", preview: "Preview", timeMode: "Time format", timeModes: {standard: "Standard", custom: "Custom"},
      timeFormat: "Custom time format", timeHelp: "Example: HH:mm:ss or A h:mm. Put plain text in [brackets].",
      hourPadding: "Leading zero", hourPaddings: {auto: "Automatic", show: "Always show", hide: "Always hide"},
      secondStyle: "Seconds style", secondStyles: {small: "Small", inline: "Same size as hours and minutes"},
      periodPosition: "AM/PM position", periodPositions: {after: "After time", before: "Before time", hidden: "Hidden"},
      marks: "Dial markings", markStyles: {hours: "Hour marks", minutes: "Minute marks", none: "Hidden"},
      numbers: "Dial numbers", numberStyles: {none: "Hidden", quarters: "12, 3, 6, 9", all: "All hours"},
      dates: {standard: "Standard", long: "With year", iso: "YYYY-MM-DD", none: "Hidden", custom: "Custom"}, format: "Custom format",
      formatHelp: "Tokens: YYYY MM M DD D dddd ddd HH H hh h mm ss A GGGG WW z Z; put plain text in [brackets].", badFormat: "That format is not valid.",
      weekday: "Show weekday", week: "Show week number", dayOfYear: "Show day of year", weekText: "Week {n}", dayText: "Day {n}",
      zones: "Other time zones", zone: "Time zone (e.g. Europe/London)", addZone: "Add time zone", removeZone: "Remove {zone}", badZone: "Unknown time zone.", dupZone: "That time zone is already shown.", manyZones: "Up to {n} time zones.",
      progress: "Progress bars", progressNames: {day: "Today", week: "This week", month: "This month", quarter: "This quarter", year: "This year"},
      countdown: "Countdown to", countdownLabel: "Countdown name", dateGroup: "Date", countdownGroup: "Countdown", addCountdown: "Add countdown", removeCountdown: "Remove countdown {n}", countdownSeconds: "Show countdown seconds", spanSeconds: "{s} s", nextEvent: "Show time until today's next event", untilNext: "Until {name}", noNext: "No more events today",
      target: "Target", left: "{span} left", passed: "{span} ago", spanDays: "{d} d {h} h {m} min", spanHours: "{h} h {m} min", spanMin: "{m} min", reset: "Reset clock"},
    ja: {button: "時計", title: "時計の表示", close: "閉じる", note: "設定はこのブラウザに保存されます。時刻はワークスペースの時計が基準です。",
      style: "見た目", styles: {digital: "デジタル", large: "デジタル（特大）", analog: "アナログ"}, size: "大きさ", sizes: {s: "小", m: "中", l: "大", xl: "特大"},
      arrangement: "時刻と日付の配置", arrangements: {auto: "自動", row: "横並び", stack: "日付を下に表示", reverse: "日付を上に表示"},
      alignment: "揃え", alignments: {auto: "自動", start: "先頭", center: "中央", end: "末尾"},
      spacing: "余白", spacings: {auto: "自動", tight: "狭い", normal: "標準", wide: "広い"},
      faceFont: "時計の書体", faceFonts: {auto: "標準", system: "システムのゴシック", mono: "等幅", serif: "明朝・セリフ"},
      faceWeight: "時計の文字の太さ", faceWeights: {auto: "標準", normal: "細め", medium: "中", bold: "太字"},
      colors: "部分別の色", colorNames: {hour: "時", minute: "分", second: "秒", separator: "区切り", period: "午前・午後"}, colorDefault: "標準の色を使う", dateBreak: "日付の改行", breaks: {auto: "必要に応じて改行", always: "常に改行", never: "改行しない"}, breakHelp: "YYYY-MM-DD|ddd のように | で空白または改行を指定します。文字としての | は [|] と記入します。",
      tone: "時計の色", tones: {auto: "標準", accent: "アクセント", green: "緑", amber: "琥珀色"},
      hour: "時刻の形式", hours: {"24": "24時間", "12": "12時間"}, seconds: "秒を表示する", date: "日付の形式",
      timeGroup: "時刻の表示", preview: "プレビュー", timeMode: "表示書式", timeModes: {standard: "標準", custom: "自由書式"},
      timeFormat: "時刻の自由書式", timeHelp: "例: HH:mm:ss または A h:mm。そのまま表示する文字は [ ] で囲みます。",
      hourPadding: "時の先頭ゼロ", hourPaddings: {auto: "自動", show: "常に表示", hide: "常に省略"},
      secondStyle: "秒の大きさ", secondStyles: {small: "小さく表示", inline: "時・分と同じ大きさ"},
      periodPosition: "午前・午後の位置", periodPositions: {after: "時刻の後", before: "時刻の前", hidden: "非表示"},
      marks: "文字盤の目盛り", markStyles: {hours: "時の目盛り", minutes: "分の目盛り", none: "非表示"},
      numbers: "文字盤の数字", numberStyles: {none: "非表示", quarters: "12・3・6・9", all: "すべて表示"},
      dates: {standard: "標準", long: "年も表示", iso: "YYYY-MM-DD", none: "非表示", custom: "自由書式"}, format: "自由書式",
      formatHelp: "使える記号: YYYY MM M DD D dddd ddd HH H hh h mm ss A GGGG WW z Z。そのまま表示する文字は [ ] で囲みます。", badFormat: "書式が正しくありません。",
      weekday: "曜日を表示する", week: "週番号を表示する", dayOfYear: "通日を表示する", weekText: "第{n}週", dayText: "年内 {n}日目",
      zones: "他のタイムゾーン", zone: "タイムゾーン（例: Europe/London）", addZone: "タイムゾーンを追加", removeZone: "{zone} を削除", badZone: "不明なタイムゾーンです。", dupZone: "すでに表示しています。", manyZones: "タイムゾーンは{n}件までです。",
      progress: "経過バー", progressNames: {day: "今日", week: "今週", month: "今月", quarter: "今四半期", year: "今年"},
      countdown: "カウントダウン先", countdownLabel: "カウントダウンの名前", dateGroup: "日付", countdownGroup: "カウントダウン", addCountdown: "カウントダウンを追加", removeCountdown: "カウントダウン {n} を削除", countdownSeconds: "カウントダウンの秒を表示する", spanSeconds: "{s}秒", nextEvent: "今日の次の予定までの時間を表示する", untilNext: "{name} まで", noNext: "今日の予定はもうありません",
      target: "目標", left: "あと {span}", passed: "{span} 経過", spanDays: "{d}日 {h}時間 {m}分", spanHours: "{h}時間 {m}分", spanMin: "{m}分", reset: "時計を標準に戻す"}
  };
  const TOKENS = ["YYYY", "YY", "MMMM", "MMM", "MM", "M", "DD", "D", "dddd", "ddd", "dd", "d", "E", "HH", "H", "hh", "h", "mm", "m", "ss", "s", "A", "a", "GGGG", "WW", "W", "ZZ", "Z", "z"].sort((a, b) => b.length - a.length);
  const STYLES = ["digital", "large", "analog"], SIZES = ["s", "m", "l", "xl"], SCALE = {s: .75, m: 1, l: 1.3, xl: 1.65};
  const DATES = ["standard", "long", "iso", "none", "custom"], BARS = ["day", "week", "month", "quarter", "year"], MAX_ZONES = 6, MAX_COUNTDOWNS = 6;
  const TIME_OPTIONS = {
    timeMode: ["standard", "custom"], hourPadding: ["auto", "show", "hide"], secondStyle: ["small", "inline"],
    arrangement: ["auto", "row", "stack", "reverse"], alignment: ["auto", "start", "center", "end"],
    spacing: ["auto", "tight", "normal", "wide"], faceFont: ["auto", "system", "mono", "serif"],
    faceWeight: ["auto", "normal", "medium", "bold"], tone: ["auto", "accent", "green", "amber"],
    periodPosition: ["after", "before", "hidden"], marks: ["hours", "minutes", "none"], numbers: ["none", "quarters", "all"]
  };
  const COLOR_KEYS = ["hour", "minute", "second", "separator", "period"];
  const DEFAULTS = () => ({style: "digital", size: "m", hour: "24", seconds: true, date: "standard", format: "YYYY-MM-DD ddd",
    timeMode: "standard", timeFormat: "HH:mm:ss", hourPadding: "auto", secondStyle: "small",
    arrangement: "auto", alignment: "auto", spacing: "auto", faceFont: "auto", faceWeight: "auto", tone: "auto",
    dateBreak: "auto", colors: {}, periodPosition: "after", marks: "hours", numbers: "none",
    weekday: true, week: true, dayOfYear: true, zones: [], progress: [], countdowns: [], countdownSeconds: false, nextEvent: false});
  const fmt = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]);
  const pad = n => String(n).padStart(2, "0");

  function parseFormat(format, dateBreaks = false) {
    if (typeof format !== "string" || !format || format.length > 128 || /[\x00-\x1f\x7f]/.test(format)) return null;
    const parts = [];
    for (let i = 0; i < format.length;) {
      if (format[i] === "[") {
        const end = format.indexOf("]", i + 1);
        if (end < 0 || format.slice(i + 1, end).includes("[")) return null;
        parts.push({literal: format.slice(i + 1, end)});
        i = end + 1;
      } else if (/[A-Za-z]/.test(format[i])) {
        const token = TOKENS.find(v => format.startsWith(v, i));
        if (!token) return null;
        parts.push({token});
        i += token.length;
      } else {
        if (format[i] === "]") return null;
        if (dateBreaks && format[i] === "|") parts.push({break: true});
        else parts.push({literal: format[i]});
        i++;
      }
    }
    return parts;
  }
  const validTimeFormat = value => Boolean(parseFormat(value)?.some(p => ["H", "HH", "h", "hh"].includes(p.token)));
  function validZone(zone) {
    if (typeof zone !== "string" || !zone || zone.length > 128 || !/^[A-Za-z][A-Za-z0-9_+./-]*$/.test(zone)) return false;
    try { new Intl.DateTimeFormat("en-US", {timeZone: zone}); return true; } catch (_) { return false; }
  }
  function validTarget(value) {
    if (typeof value !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(value)) return false;
    const at = Date.parse(value + "Z");
    return Number.isFinite(at) && new Date(at).toISOString().slice(0, 16) === value;
  }
  // Each unusable value falls back on its own, keeping the rest of the settings.
  function read(raw) {
    const out = DEFAULTS(), v = raw && typeof raw === "object" ? raw : {};
    const pick = (key, ok) => { if (ok(v[key])) out[key] = v[key]; };
    pick("style", x => STYLES.includes(x)); pick("size", x => SIZES.includes(x)); pick("hour", x => x === "24" || x === "12");
    for (const [key, options] of Object.entries(TIME_OPTIONS)) pick(key, x => options.includes(x));
    pick("timeFormat", validTimeFormat);
    pick("date", x => DATES.includes(x)); pick("format", x => Boolean(parseFormat(x, true)));
    pick("dateBreak", x => ["auto", "always", "never"].includes(x));
    for (const key of COLOR_KEYS) {
      const color = v.colors?.[key];
      if (typeof color === "string" && /^#[0-9a-fA-F]{6}$/.test(color)) out.colors[key] = color.toLowerCase();
    }
    for (const key of ["seconds", "weekday", "week", "dayOfYear", "nextEvent", "countdownSeconds"]) pick(key, x => typeof x === "boolean");
    if (Array.isArray(v.zones)) out.zones = [...new Set(v.zones.filter(validZone))].slice(0, MAX_ZONES);
    if (Array.isArray(v.progress)) out.progress = BARS.filter(b => v.progress.includes(b));
    const targets = Array.isArray(v.countdowns) ? v.countdowns : v.target || v.label ? [v] : [];
    out.countdowns = targets.filter(x => x && typeof x === "object").slice(0, MAX_COUNTDOWNS)
      .map(x => ({target: validTarget(x.target) ? x.target : "", label: typeof x.label === "string" ? x.label.slice(0, 80) : ""}));
    return out;
  }
  function isoWeek(d) {
    const x = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
    x.setUTCDate(x.getUTCDate() + 4 - (x.getUTCDay() || 7));
    return {year: x.getUTCFullYear(), week: Math.ceil(((x - Date.UTC(x.getUTCFullYear(), 0, 1)) / 86400000 + 1) / 7)};
  }
  const dayOfYear = d => Math.floor((Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - Date.UTC(d.getUTCFullYear(), 0, 0)) / 86400000);
  function progress(d) {
    const day = (d.getUTCHours() * 3600 + d.getUTCMinutes() * 60 + d.getUTCSeconds()) / 86400;
    const year = d.getUTCFullYear(), days = (Date.UTC(year + 1, 0, 1) - Date.UTC(year, 0, 1)) / 86400000;
    const month = d.getUTCMonth(), quarter = Math.floor(month / 3) * 3;
    const fraction = (start, end) => {
      const from = Date.UTC(year, start, 1), to = Date.UTC(year, end, 1);
      return (d.getTime() - from) / (to - from);
    };
    return {day, week: ((d.getUTCDay() + 6) % 7 + day) / 7, month: fraction(month, month + 1),
      quarter: fraction(quarter, quarter + 3), year: (dayOfYear(d) - 1 + day) / days};
  }

  function create({lang, field, nextEvent, onChange}) {
    const t = copy[lang], locale = lang === "ja" ? "ja-JP" : "en-US";
    const $ = id => document.getElementById(id);
    let settings = DEFAULTS(), last = null, hands = null, preview = null, previewHands = null, previewSide = null;
    try { settings = read(JSON.parse(localStorage.getItem("desk-clock"))); } catch (_) {}
    const zoneFormats = new Map(), localFormats = new Map(), dateSignatures = new WeakMap();
    const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
    const set = (node, text) => { if (node.textContent !== text) node.textContent = text; node.hidden = !text; };
    const intl = (d, options) => {
      const key = JSON.stringify(options);
      if (!localFormats.has(key)) localFormats.set(key, new Intl.DateTimeFormat(locale, {...options, timeZone: "UTC"}));
      return localFormats.get(key).format(d);
    };
    const hourText = h => {
      const twelve = settings.hour === "12", hour = twelve ? h % 12 || 12 : h;
      return settings.hourPadding === "show" || (settings.hourPadding === "auto" && !twelve) ? pad(hour) : String(hour);
    };
    const period = h => settings.hour !== "12" ? "" : h < 12 ? (lang === "ja" ? "午前" : "AM") : (lang === "ja" ? "午後" : "PM");

    function formatParts(format, d, offset, dateBreaks = false) {
      const h = d.getUTCHours(), month = d.getUTCMonth() + 1, w = isoWeek(d);
      const sign = offset < 0 ? "-" : "+", oh = pad(Math.floor(Math.abs(offset) / 60)), om = pad(Math.abs(offset) % 60);
      const values = {
        YYYY: String(d.getUTCFullYear()), YY: pad(d.getUTCFullYear() % 100), MMMM: intl(d, {month: "long"}), MMM: intl(d, {month: "short"}), MM: pad(month), M: String(month),
        DD: pad(d.getUTCDate()), D: String(d.getUTCDate()), dddd: intl(d, {weekday: "long"}), ddd: intl(d, {weekday: "short"}), dd: intl(d, {weekday: lang === "ja" ? "narrow" : "short"}).slice(0, 2), d: String(d.getUTCDay()), E: String(d.getUTCDay() || 7),
        HH: pad(h), H: String(h), hh: pad(h % 12 || 12), h: String(h % 12 || 12), mm: pad(d.getUTCMinutes()), m: String(d.getUTCMinutes()), ss: pad(d.getUTCSeconds()), s: String(d.getUTCSeconds()),
        A: h < 12 ? "AM" : "PM", a: h < 12 ? "am" : "pm", GGGG: String(w.year), WW: pad(w.week), W: String(w.week),
        Z: sign + oh + ":" + om, ZZ: sign + oh + om, z: "UTC" + sign + oh + ":" + om
      };
      return parseFormat(format, dateBreaks).map(p => ({...p, value: p.token ? values[p.token] : p.literal || ""}));
    }
    function dateText(d, offset) {
      const weekday = settings.weekday ? {weekday: "short"} : {};
      if (settings.date === "none") return "";
      if (settings.date === "custom") return formatParts(settings.format, d, offset, true)
        .map(p => p.break ? (settings.dateBreak === "always" ? "\n" : " ") : p.value).join("");
      if (settings.date === "iso") return d.toISOString().slice(0, 10) + (settings.weekday ? " " + intl(d, {weekday: "short"}) : "");
      return intl(d, {...(settings.date === "long" ? {year: "numeric"} : {}), month: "long", day: "numeric", ...weekday});
    }
    function span(ms) {
      const total = Math.floor(ms / 60000), d = Math.floor(total / 1440), h = Math.floor(total % 1440 / 60), m = total % 60;
      return d ? fmt(t.spanDays, {d, h, m}) : h ? fmt(t.spanHours, {h, m}) : fmt(t.spanMin, {m});
    }

    function dial() {
      const ns = "http://www.w3.org/2000/svg";
      const shape = (tag, attributes) => { const n = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(attributes)) n.setAttribute(k, v); return n; };
      const svg = shape("svg", {viewBox: "0 0 100 100", class: "dial", "aria-hidden": "true"});
      svg.append(shape("circle", {cx: 50, cy: 50, r: 48, class: "face"}));
      const step = settings.marks === "minutes" ? 1 : 5;
      if (settings.marks !== "none") {
        for (let i = 0; i < 60; i += step) {
          svg.append(shape("line", {x1: 50, y1: 5, x2: 50, y2: i % 5 ? 7 : i % 15 ? 9 : 13,
            class: i % 5 ? "mark minute-mark" : "mark", transform: "rotate(" + i * 6 + " 50 50)"}));
        }
      }
      if (settings.numbers !== "none") {
        for (let n = 12; n > 0; n -= settings.numbers === "quarters" ? 3 : 1) {
          const angle = n * Math.PI / 6, radius = 31;
          const number = shape("text", {x: 50 + radius * Math.sin(angle), y: 50 - radius * Math.cos(angle),
            class: "dial-number", "text-anchor": "middle", "dominant-baseline": "central"});
          number.textContent = String(n);
          svg.append(number);
        }
      }
      const hand = (cls, top) => { const n = shape("line", {x1: 50, y1: 54, x2: 50, y2: top, class: "hand " + cls}); svg.append(n); return n; };
      return {svg, hour: hand("hour", 26), minute: hand("minute", 14), second: settings.seconds ? hand("second", 10) : null};
    }

    function buildFace(face) {
      const faceHands = settings.style === "analog" ? dial() : null;
      face.removeAttribute("aria-label");
      face.toggleAttribute("data-custom-time", !faceHands && settings.timeMode === "custom");
      face.toggleAttribute("data-inline-seconds", !faceHands && settings.timeMode === "standard" && settings.secondStyle === "inline" && settings.seconds);
      face.toggleAttribute("data-period-before", settings.periodPosition === "before");
      face.replaceChildren(...(faceHands ? [faceHands.svg] : []));
      return faceHands;
    }

    function faceParts(d, offset, compact = false) {
      if (settings.style !== "analog" && settings.timeMode === "custom") {
        const segments = formatParts(settings.timeFormat, d, offset).map(p => ({
          value: p.value,
          kind: ["H", "HH", "h", "hh"].includes(p.token) ? "hour"
            : ["m", "mm"].includes(p.token) ? "minute"
            : ["s", "ss"].includes(p.token) ? "second"
            : ["A", "a"].includes(p.token) ? "period"
            : p.literal && /^[\s:.,/-]+$/.test(p.literal) ? "separator" : ""
        }));
        return {time: segments.map(p => p.value).join(""), segments};
      }
      const h = d.getUTCHours(), marker = settings.periodPosition === "hidden" ? "" : period(h);
      const hour = hourText(h), minute = pad(d.getUTCMinutes());
      const time = hour + ":" + minute;
      const seconds = settings.seconds && settings.style !== "analog" && !compact ? pad(d.getUTCSeconds()) : "";
      return {time: settings.secondStyle === "inline" && seconds ? time + ":" + seconds : time,
        seconds: settings.secondStyle === "inline" ? "" : seconds, marker, hour, minute,
        inline: settings.secondStyle === "inline" ? seconds : ""};
    }

    function faceText({time, seconds, marker}) {
      const value = time + (seconds ? ":" + seconds : "");
      if (!marker) return value;
      return settings.periodPosition === "before" ? marker + " " + value : value + " " + marker;
    }

    function renderFace(face, faceHands, d, parts) {
      if (faceHands) {
        const h = d.getUTCHours(), m = d.getUTCMinutes(), s = d.getUTCSeconds();
        faceHands.hour.setAttribute("transform", "rotate(" + ((h % 12) * 30 + m / 2) + " 50 50)");
        faceHands.minute.setAttribute("transform", "rotate(" + (m * 6 + s / 10) + " 50 50)");
        faceHands.second?.setAttribute("transform", "rotate(" + s * 6 + " 50 50)");
        face.setAttribute("aria-label", faceText(parts));
        return;
      }
      const part = (kind, value, small = false) => el(small ? "small" : "span", "clock-part-" + kind, value);
      if (parts.segments) {
        face.replaceChildren(...parts.segments.map(p => p.kind ? part(p.kind, p.value) : p.value));
        return;
      }
      const nodes = [part("hour", parts.hour), part("separator", ":"), part("minute", parts.minute)];
      if (parts.inline) nodes.push(part("separator", ":"), part("second", parts.inline));
      if (parts.seconds) {
        const seconds = part("second", parts.seconds, true);
        seconds.classList.add("sec-part");
        nodes.push(seconds);
      }
      if (parts.marker) {
        const label = part("period", parts.marker, true);
        label.classList.add("period");
        if (settings.periodPosition === "before") nodes.unshift(label);
        else nodes.push(label);
      }
      face.replaceChildren(...nodes);
    }

    function renderDate(node, d, offset) {
      if (settings.date !== "custom") {
        if (dateSignatures.has(node)) {
          dateSignatures.delete(node);
          node.replaceChildren();
        }
        set(node, dateText(d, offset));
        return;
      }
      const parts = formatParts(settings.format, d, offset, true);
      const signature = JSON.stringify([settings.format, settings.dateBreak, parts]);
      if (dateSignatures.get(node) === signature) return;
      dateSignatures.set(node, signature);
      const nodes = [];
      let buffer = "";
      for (const p of parts) {
        if (!p.break) { buffer += p.value; continue; }
        if (settings.dateBreak === "always") {
          if (buffer) nodes.push(buffer);
          buffer = "";
          nodes.push(el("br"));
        } else {
          buffer += " ";
          if (settings.dateBreak === "auto") {
            nodes.push(buffer);
            buffer = "";
            nodes.push(el("wbr"));
          }
        }
      }
      if (buffer) nodes.push(buffer);
      node.replaceChildren(...nodes);
      node.hidden = !node.textContent && !nodes.some(n => n.nodeName === "BR");
    }

    // Rebuild only what the settings decide; tick() then fills in the values.
    function presentation(main) {
      if (!main) return;
      for (const key of ["arrangement", "alignment", "spacing", "faceFont", "faceWeight", "tone"]) {
        main.dataset[key] = settings[key];
      }
      for (const key of COLOR_KEYS) {
        if (settings.colors[key]) main.style.setProperty("--clock-" + key + "-color", settings.colors[key]);
        else main.style.removeProperty?.("--clock-" + key + "-color");
        if (main.toggleAttribute) main.toggleAttribute("data-color-" + key, Boolean(settings.colors[key]));
      }
    }

    function build() {
      const zone = $("clock-zone"), face = $("clock");
      zone.dataset.style = settings.style;
      presentation(zone.querySelector(".clock-main"));
      zone.style.setProperty("--clock-scale", SCALE[settings.size]);
      hands = buildFace(face);
      if (preview) previewHands = buildFace(preview);
      $("clock-countdown").replaceChildren(...settings.countdowns.map(() => el("li", "clock-until")));
      $("clock-zones").replaceChildren(...settings.zones.map(name => {
        const row = el("li");
        row.dataset.zone = name;
        row.append(el("span", "zone-name", name.split("/").pop().replaceAll("_", " ")), el("span", "zone-day muted"), el("strong", "zone-time"));
        row.title = name;
        return row;
      }));
      $("clock-bars").replaceChildren(...settings.progress.map(name => {
        const row = el("li"), bar = el("div", "bar"), fill = el("b");
        row.dataset.bar = name;
        bar.setAttribute("role", "progressbar"); bar.setAttribute("aria-label", t.progressNames[name]);
        bar.setAttribute("aria-valuemin", "0"); bar.setAttribute("aria-valuemax", "100");
        bar.append(fill);
        row.append(el("span", "", t.progressNames[name]), bar, el("span", "bar-value"));
        return row;
      }));
      $("clock-zones").hidden = !settings.zones.length;
      $("clock-bars").hidden = !settings.progress.length;
      if (last) render(last.d, last.instant, last.offset);
    }

    function render(d, instant, offset) {
      last = {d, instant, offset};
      const parts = faceParts(d, offset);
      renderFace($("clock"), hands, d, parts);
      if (preview?.closest("dialog")?.open && !$("clock-content").hidden) renderFace(preview, previewHands, d, parts);
      renderDate($("clock-date"), d, offset);
      if (previewSide) {
        renderDate(previewSide.children[0], d, offset);
      }
      const week = [];
      if (settings.week) week.push(fmt(t.weekText, {n: isoWeek(d).week}));
      if (settings.dayOfYear) week.push(fmt(t.dayText, {n: dayOfYear(d)}));
      const weekText = week.length ? [d.getUTCFullYear(), ...week].join(" · ") : "";
      set($("clock-week"), weekText);
      if (previewSide) set(previewSide.children[1], weekText);
      for (const row of $("clock-zones").children) {
        const name = row.dataset.zone;
        if (!zoneFormats.has(name)) zoneFormats.set(name, new Intl.DateTimeFormat("en-US", {timeZone: name, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit"}));
        const p = Object.fromEntries(zoneFormats.get(name).formatToParts(instant).map(x => [x.type, x.value]));
        const hour = Number(p.hour) % 24;
        const days = Math.round((Date.UTC(p.year, p.month - 1, p.day) - Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate())) / 86400000);
        row.querySelector(".zone-day").textContent = days ? (days > 0 ? "+" : "") + days : "";
        row.querySelector(".zone-time").textContent = (period(hour) + " " + hourText(hour) + ":" + p.minute).trim();
      }
      const done = progress(d);
      for (const row of $("clock-bars").children) {
        const percent = Math.floor(done[row.dataset.bar] * 100);
        row.querySelector("b").style.width = percent + "%";
        row.querySelector(".bar").setAttribute("aria-valuenow", String(percent));
        row.querySelector(".bar-value").textContent = percent + "%";
      }
      const countdowns = $("clock-countdown");
      settings.countdowns.forEach(({target, label}, index) => {
        if (!target) return;
        const diff = Date.parse(target + "Z") - d.getTime();
        const unit = settings.countdownSeconds ? 1000 : 60000;
        const ms = diff > 0 ? Math.ceil(diff / unit) * unit : -diff;
        const duration = span(ms) + (settings.countdownSeconds
          ? " " + fmt(t.spanSeconds, {s: Math.floor(ms / 1000) % 60}) : "");
        set(countdowns.children[index], (label || t.target) + ": " + fmt(diff > 0 ? t.left : t.passed, {span: duration}));
      });
      countdowns.hidden = !settings.countdowns.some(entry => entry.target);
      for (const row of countdowns.children) row.hidden = !row.textContent;
      let next = "";
      const h = d.getUTCHours(), m = d.getUTCMinutes();
      if (settings.nextEvent) {
        const found = nextEvent(pad(h) + ":" + pad(m));
        if (!found) next = found === null ? "" : t.noNext; // null: not loaded yet
        else {
          const [eh, em] = found.time.split(":").map(Number);
          next = fmt(t.untilNext, {name: found.title}) + ": " + fmt(t.left, {span: span(((eh - h) * 60 + em - m) * 60000)});
        }
      }
      set($("clock-next"), next);
    }

    function change(patch, focus) {
      settings = read({...settings, ...patch});
      try { localStorage.setItem("desk-clock", JSON.stringify(settings)); } catch (_) {}
      build();
      onChange?.(read(settings));
      if (focus) renderDialog(focus);
    }

    function renderDialog(focus) {
      const box = $("clock-content"), keep = box.scrollTop;
      const keyed = (node, key) => { node.dataset.key = key; return node; };
      const select = (key, label, options, names) => {
        const s = keyed(el("select"), key);
        for (const v of options) { const o = el("option", "", names[v]); o.value = v; s.append(o); }
        s.value = settings[key]; s.onchange = () => change({[key]: s.value}, key);
        return field(label, s);
      };
      const check = (key, label, checked, apply) => {
        const input = keyed(el("input"), key);
        input.type = "checkbox"; input.checked = checked; input.onchange = () => apply(input.checked);
        const row = el("label", "clock-check"); row.append(input, label);
        return row;
      };
      const toggle = (key, label) => check(key, label, settings[key], on => change({[key]: on}, key));
      const text = (key, label, type, apply) => {
        const input = keyed(el("input"), key);
        input.type = type; input.value = settings[key] ?? "";
        input.onchange = () => apply(input.value);
        return field(label, input);
      };
      const group = (title, ...nodes) => { const g = el("fieldset", "layout-col"); g.append(el("legend", "", title), ...nodes); return g; };
      const error = el("p", "clock-error"); error.setAttribute("role", "alert");
      const grid = (...nodes) => { const g = el("div", "detail-fields"); g.append(...nodes); return g; };

      const appearance = grid(select("style", t.style, STYLES, t.styles), select("size", t.size, SIZES, t.sizes),
        select("arrangement", t.arrangement, TIME_OPTIONS.arrangement, t.arrangements),
        select("alignment", t.alignment, TIME_OPTIONS.alignment, t.alignments),
        select("spacing", t.spacing, TIME_OPTIONS.spacing, t.spacings),
        select("faceFont", t.faceFont, TIME_OPTIONS.faceFont, t.faceFonts),
        select("faceWeight", t.faceWeight, TIME_OPTIONS.faceWeight, t.faceWeights),
        select("tone", t.tone, TIME_OPTIONS.tone, t.tones));
      const option = (key, label, names) => select(key, label, TIME_OPTIONS[key], names);
      const colorRows = COLOR_KEYS.map(key => {
        const row = el("div", "clock-color-row");
        const color = keyed(el("input"), "color-" + key);
        color.type = "color"; color.value = settings.colors[key] || "#64748b";
        color.disabled = !settings.colors[key];
        color.setAttribute("aria-label", t.colorNames[key]);
        const reset = keyed(el("input"), "color-default-" + key);
        reset.type = "checkbox"; reset.checked = !settings.colors[key];
        const update = value => {
          const colors = {...settings.colors};
          if (value) colors[key] = value; else delete colors[key];
          change({colors}, "color-default-" + key);
        };
        reset.onchange = () => update(reset.checked ? "" : color.value);
        color.onchange = () => {
          const colors = {...settings.colors, [key]: color.value};
          change({colors});
        };
        const label = el("label", "clock-check");
        reset.setAttribute("aria-label", t.colorNames[key] + " · " + t.colorDefault);
        label.append(reset, t.colorDefault);
        row.append(el("span", "", t.colorNames[key]), color, label);
        return row;
      });
      const timeNodes = [];
      if (settings.style === "analog") {
        timeNodes.push(grid(option("marks", t.marks, t.markStyles), option("numbers", t.numbers, t.numberStyles)),
          toggle("seconds", t.seconds));
      } else {
        timeNodes.push(grid(option("timeMode", t.timeMode, t.timeModes)));
        if (settings.timeMode === "custom") {
          const field = text("timeFormat", t.timeFormat, "text", value => {
            const valid = validTimeFormat(value);
            input.setAttribute("aria-invalid", String(!valid));
            error.textContent = valid ? "" : t.badFormat + " " + t.timeHelp;
            if (valid) change({timeFormat: value});
          });
          const input = field.querySelector("input");
          input.maxLength = 128;
          timeNodes.push(field, el("p", "muted", t.timeHelp));
        } else {
          const timeFields = [select("hour", t.hour, ["24", "12"], t.hours), option("hourPadding", t.hourPadding, t.hourPaddings)];
          if (settings.hour === "12") timeFields.push(option("periodPosition", t.periodPosition, t.periodPositions));
          if (settings.seconds) timeFields.push(option("secondStyle", t.secondStyle, t.secondStyles));
          timeNodes.push(grid(...timeFields), toggle("seconds", t.seconds));
        }
      }

      const dateNodes = [grid(select("date", t.date, DATES, t.dates))];
      if (settings.date === "custom") {
        const input = text("format", t.format, "text", value => {
          if (parseFormat(value, true)) change({format: value}, "format"); else error.textContent = t.badFormat;
        });
        dateNodes.push(input, el("p", "muted", t.formatHelp), option("dateBreak", t.dateBreak, t.breaks), el("p", "muted", t.breakHelp));
      }
      dateNodes.push(toggle("weekday", t.weekday), toggle("week", t.week), toggle("dayOfYear", t.dayOfYear));

      const zoneHour = settings.style === "analog" || settings.timeMode === "custom"
        ? [grid(select("hour", t.hour, ["24", "12"], t.hours), option("hourPadding", t.hourPadding, t.hourPaddings))] : [];
      const zoneRows = settings.zones.map((name, i) => {
        const row = el("div", "layout-row"), remove = keyed(el("button", "go", "×"), "zone-" + i);
        remove.type = "button"; remove.setAttribute("aria-label", fmt(t.removeZone, {zone: name}));
        remove.onclick = () => change({zones: settings.zones.filter(z => z !== name)}, "zone");
        row.append(el("label", "", name), remove);
        return row;
      });
      const zoneInput = keyed(el("input"), "zone");
      zoneInput.setAttribute("list", "clock-zone-list"); zoneInput.autocomplete = "off";
      const list = el("datalist"); list.id = "clock-zone-list";
      for (const name of Intl.supportedValuesOf?.("timeZone") || []) { const o = el("option"); o.value = name; list.append(o); }
      const add = keyed(el("button", "go", t.addZone), "zone-add"); add.type = "button";
      const addZone = () => {
        const name = zoneInput.value.trim();
        if (!validZone(name)) error.textContent = t.badZone;
        else if (settings.zones.includes(name)) error.textContent = t.dupZone;
        else if (settings.zones.length >= MAX_ZONES) error.textContent = fmt(t.manyZones, {n: MAX_ZONES});
        else change({zones: [...settings.zones, name]}, "zone");
      };
      add.onclick = addZone;
      zoneInput.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); addZone(); } };

      const bars = BARS.map(name => check("bar-" + name, t.progressNames[name], settings.progress.includes(name),
        on => change({progress: on ? [...settings.progress, name] : settings.progress.filter(x => x !== name)}, "bar-" + name)));
      const countdownRows = settings.countdowns.map((entry, index) => {
        const fields = ["label", "target"].map(key => {
          const fieldKey = key + "-" + index, input = keyed(el("input"), fieldKey);
          input.type = key === "label" ? "text" : "datetime-local";
          if (key === "label") input.maxLength = 80;
          input.value = entry[key];
          input.onchange = () => change({countdowns: settings.countdowns.map((row, i) =>
            i === index ? {...row, [key]: input.value} : row)});
          return field(key === "label" ? t.countdownLabel : t.countdown, input);
        });
        const remove = el("button", "go", fmt(t.removeCountdown, {n: index + 1}));
        remove.type = "button";
        remove.onclick = () => change({countdowns: settings.countdowns.filter((_, i) => i !== index)}, "countdown-add");
        return grid(...fields, remove);
      });
      const addCountdown = keyed(el("button", "go", t.addCountdown), "countdown-add");
      addCountdown.type = "button";
      addCountdown.disabled = settings.countdowns.length >= MAX_COUNTDOWNS;
      addCountdown.onclick = () => change({countdowns: [...settings.countdowns, {target: "", label: ""}]}, "label-" + settings.countdowns.length);
      const reset = keyed(el("button", "go", t.reset), "reset"); reset.type = "button";
      reset.onclick = () => change(DEFAULTS(), "reset");
      const actions = el("div", "layout-actions"); actions.append(reset);

      const previewMain = el("div", "clock-main clock-preview-main");
      presentation(previewMain);
      preview = el("div", "clock-preview clock-time");
      previewSide = el("div", "clock-side");
      previewSide.append(el("div", "clock-date"), el("div", "muted"));
      previewMain.append(preview, previewSide);
      previewMain.style.setProperty("--clock-scale", SCALE[settings.size] * (settings.style === "large" ? 1.3 : 1));
      preview.setAttribute("role", "timer");
      previewHands = buildFace(preview);
      if (last) {
        renderFace(preview, previewHands, last.d, faceParts(last.d, last.offset));
        renderDate(previewSide.children[0], last.d, last.offset);
        const details = [];
        if (settings.week) details.push(fmt(t.weekText, {n: isoWeek(last.d).week}));
        if (settings.dayOfYear) details.push(fmt(t.dayText, {n: dayOfYear(last.d)}));
        set(previewSide.children[1], details.length ? [last.d.getUTCFullYear(), ...details].join(" · ") : "");
      }
      box.replaceChildren(
        el("p", "muted", t.note), error,
        group(t.preview, previewMain), appearance, group(t.colors, ...colorRows), group(t.timeGroup, ...timeNodes),
        group(t.dateGroup, ...dateNodes),
        group(t.zones, ...zoneHour, ...zoneRows, field(t.zone, zoneInput), list, add),
        group(t.progress, ...bars),
        group(t.countdownGroup, ...countdownRows, addCountdown, toggle("countdownSeconds", t.countdownSeconds), toggle("nextEvent", t.nextEvent)),
        actions);
      box.scrollTop = keep;
      if (focus) box.querySelector('[data-key="' + focus + '"]')?.focus();
    }

    build();
    return {
      render,
      renderSettings: renderDialog,
      getSettings: () => read(settings),
      getTimeText: compact => last ? faceText(faceParts(last.d, last.offset, compact)) : "",
      applySettings: value => {
        const next = read(value);
        if (JSON.stringify(next) === JSON.stringify(settings)) return;
        settings = next;
        build();
      }
    };
  }
  return {create, read, parseFormat, validZone, progress};
})();
