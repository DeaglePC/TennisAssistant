const state = {
  duration: 0,
  videoName: "",
  hits: [],
  reviews: [],
  filter: "all",
};

const els = {
  video: document.querySelector("#video"),
  videoInput: document.querySelector("#videoInput"),
  dataInput: document.querySelector("#dataInput"),
  dropZone: document.querySelector("#dropZone"),
  emptyState: document.querySelector("#emptyState"),
  sessionMeta: document.querySelector("#sessionMeta"),
  timeline: document.querySelector("#timeline"),
  playedBar: document.querySelector("#playedBar"),
  reviewTrack: document.querySelector("#reviewTrack"),
  hitTrack: document.querySelector("#hitTrack"),
  playhead: document.querySelector("#playhead"),
  currentTimeLabel: document.querySelector("#currentTimeLabel"),
  durationLabel: document.querySelector("#durationLabel"),
  hitCount: document.querySelector("#hitCount"),
  reviewCount: document.querySelector("#reviewCount"),
  longRallyCount: document.querySelector("#longRallyCount"),
  reviewList: document.querySelector("#reviewList"),
  template: document.querySelector("#reviewItemTemplate"),
  loadDemoButton: document.querySelector("#loadDemoButton"),
  filters: [...document.querySelectorAll(".filter")],
};

function formatTime(seconds) {
  const safe = Math.max(0, Number(seconds) || 0);
  const whole = Math.floor(safe);
  const ms = Math.round((safe - whole) * 1000);
  const h = Math.floor(whole / 3600);
  const m = Math.floor((whole % 3600) / 60);
  const s = whole % 60;
  const base = h
    ? `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`
    : `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
  return `${base}.${String(ms).padStart(3, "0")}`;
}

function parseTime(value) {
  if (!value) return 0;
  const parts = String(value).trim().replace(",", ".").split(":").map(Number);
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
  if (parts.length === 2) return parts[0] * 60 + parts[1];
  return Number(parts[0]) || 0;
}

function splitCsvLine(line) {
  const cells = [];
  let current = "";
  let quoted = false;
  for (let i = 0; i < line.length; i += 1) {
    const char = line[i];
    const next = line[i + 1];
    if (char === '"' && quoted && next === '"') {
      current += '"';
      i += 1;
    } else if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      cells.push(current);
      current = "";
    } else {
      current += char;
    }
  }
  cells.push(current);
  return cells.map((cell) => cell.trim());
}

function parseCsv(text) {
  const lines = text.split(/\r?\n/).filter((line) => line.trim());
  if (!lines.length) return [];
  const headers = splitCsvLine(lines[0]);
  return lines.slice(1).map((line) => {
    const row = {};
    splitCsvLine(line).forEach((cell, index) => {
      row[headers[index]] = cell;
    });
    return row;
  });
}

function parseMarkdownReviewIndex(text) {
  return text
    .split(/\r?\n/)
    .filter((line) => /^\|\s*(rally|error_before|coach_feedback)_/.test(line))
    .map((line) => {
      const cells = line
        .split("|")
        .slice(1, -1)
        .map((cell) => cell.trim().replace(/^`|`$/g, ""));
      const [clipId, range, clipType, hitCount, score, focus, path] = cells;
      const [start, end] = range.split("-").map((part) => parseTime(part));
      return {
        id: clipId,
        start,
        end,
        type: clipType,
        hitCount: Number(hitCount) || 0,
        score: Number(score) || 0,
        focus,
        path,
      };
    });
}

function normalizeReviewFromRally(row) {
  return {
    id: row.segment_id,
    start: Number(row.start_sec) || parseTime(row.start),
    end: Number(row.end_sec) || parseTime(row.end),
    type: row.segment_type || "完整 rally",
    hitCount: Number(row.hit_count) || 0,
    score: Number(row.score) || 0,
    focus: row.focus || "观察准备、转肩、击球点和随挥恢复是否稳定。",
    path: "",
  };
}

function mergeReviews(incoming) {
  const byId = new Map(state.reviews.map((item) => [item.id, item]));
  incoming.forEach((item) => {
    if (item.id && Number.isFinite(item.start) && Number.isFinite(item.end)) {
      byId.set(item.id, { ...byId.get(item.id), ...item });
    }
  });
  state.reviews = [...byId.values()].sort((a, b) => b.score - a.score || a.start - b.start);
}

function setVideoFile(file) {
  if (!file) return;
  if (els.video.src) URL.revokeObjectURL(els.video.src);
  els.video.src = URL.createObjectURL(file);
  state.videoName = file.name;
  els.emptyState.style.display = "none";
  els.sessionMeta.textContent = file.name;
}

async function readFile(file) {
  const text = await file.text();
  const name = file.name.toLowerCase();
  if (name.endsWith("hit_events.csv")) {
    state.hits = parseCsv(text)
      .map((row) => ({
        index: Number(row.index) || 0,
        time: Number(row.time_sec) || parseTime(row.timestamp),
        energy: Number(row.energy) || 0,
      }))
      .filter((item) => Number.isFinite(item.time));
  } else if (name.endsWith("rally_segments.csv")) {
    mergeReviews(parseCsv(text).map(normalizeReviewFromRally));
  } else if (name.endsWith("review_index.md")) {
    mergeReviews(parseMarkdownReviewIndex(text));
  }
  render();
}

async function handleFiles(files) {
  const list = [...files];
  const videoFile = list.find((file) => file.type.startsWith("video/"));
  if (videoFile) setVideoFile(videoFile);
  await Promise.all(
    list
      .filter((file) => !file.type.startsWith("video/"))
      .map((file) => readFile(file)),
  );
}

async function loadDefaultOutput() {
  const files = [
    ["../output/hit_events.csv", "hits"],
    ["../output/rally_segments.csv", "rallies"],
    ["../output/review_index.md", "index"],
  ];
  let loaded = 0;
  for (const [url, type] of files) {
    try {
      const response = await fetch(url, { cache: "no-store" });
      if (!response.ok) continue;
      const text = await response.text();
      if (type === "hits") {
        state.hits = parseCsv(text).map((row) => ({
          index: Number(row.index) || 0,
          time: Number(row.time_sec) || parseTime(row.timestamp),
          energy: Number(row.energy) || 0,
        }));
      } else if (type === "rallies") {
        mergeReviews(parseCsv(text).map(normalizeReviewFromRally));
      } else {
        mergeReviews(parseMarkdownReviewIndex(text));
      }
      loaded += 1;
    } catch (_) {
      // File access can be blocked when opening index.html directly.
    }
  }
  els.sessionMeta.textContent = loaded
    ? `${state.videoName || "当前视频"}，已读取 ${loaded} 个默认输出文件`
    : "未能读取默认输出，请拖入 CSV/Markdown 文件";
  render();
}

function markerLeft(seconds) {
  if (!state.duration) return 0;
  return Math.min(100, Math.max(0, (seconds / state.duration) * 100));
}

function renderTimeline() {
  els.hitTrack.innerHTML = "";
  els.reviewTrack.innerHTML = "";
  for (const review of state.reviews) {
    const segment = document.createElement("button");
    segment.className = "review-segment";
    if (review.type === "长回合") segment.classList.add("long");
    if (review.type === "失误前后") segment.classList.add("error");
    segment.style.left = `${markerLeft(review.start)}%`;
    segment.style.width = `${Math.max(0.25, markerLeft(review.end) - markerLeft(review.start))}%`;
    segment.title = `${review.id} ${review.type} ${formatTime(review.start)} - ${formatTime(review.end)}`;
    segment.addEventListener("click", (event) => {
      event.stopPropagation();
      seekTo(review.start, true);
    });
    els.reviewTrack.appendChild(segment);
  }
  for (const hit of state.hits) {
    const marker = document.createElement("button");
    marker.className = "hit-marker";
    marker.style.left = `${markerLeft(hit.time)}%`;
    marker.title = `击球点 ${hit.index || ""} ${formatTime(hit.time)}`;
    marker.addEventListener("click", (event) => {
      event.stopPropagation();
      seekTo(hit.time, true);
    });
    els.hitTrack.appendChild(marker);
  }
}

function renderReviewList() {
  const visible = state.reviews.filter((item) => state.filter === "all" || item.type === state.filter);
  els.reviewList.innerHTML = "";
  if (!visible.length) {
    const empty = document.createElement("div");
    empty.className = "review-item";
    empty.textContent = "暂无复盘点。导入 rally_segments.csv 或 review_index.md 后会显示在这里。";
    els.reviewList.appendChild(empty);
    return;
  }
  visible.forEach((review) => {
    const node = els.template.content.firstElementChild.cloneNode(true);
    node.dataset.id = review.id;
    node.querySelector(".review-type").textContent = review.type;
    node.querySelector(".review-title").textContent = `${review.id} · ${review.hitCount || 0} 拍 · ${Math.round(review.score || 0)} 分`;
    node.querySelector(".review-time").textContent = `${formatTime(review.start)} - ${formatTime(review.end)}`;
    node.querySelector(".review-focus").textContent = review.focus || "查看这一段的准备、脚步、击球点和恢复。";
    node.addEventListener("click", () => seekTo(review.start, true));
    els.reviewList.appendChild(node);
  });
}

function renderStats() {
  els.hitCount.textContent = String(state.hits.length);
  els.reviewCount.textContent = String(state.reviews.length);
  els.longRallyCount.textContent = String(state.reviews.filter((item) => item.type === "长回合").length);
}

function renderPlayback() {
  const current = els.video.currentTime || 0;
  const pct = markerLeft(current);
  els.playedBar.style.width = `${pct}%`;
  els.playhead.style.left = `${pct}%`;
  els.currentTimeLabel.textContent = formatTime(current);
  els.durationLabel.textContent = `/ ${formatTime(state.duration)}`;
  document.querySelectorAll(".review-item").forEach((item) => {
    const review = state.reviews.find((entry) => entry.id === item.dataset.id);
    item.classList.toggle("is-active", Boolean(review && current >= review.start && current <= review.end));
  });
}

function render() {
  renderStats();
  renderTimeline();
  renderReviewList();
  renderPlayback();
}

function seekTo(seconds, play = false) {
  if (!Number.isFinite(seconds)) return;
  els.video.currentTime = Math.min(Math.max(0, seconds), state.duration || seconds);
  if (play) els.video.play().catch(() => {});
  renderPlayback();
}

els.videoInput.addEventListener("change", (event) => handleFiles(event.target.files));
els.dataInput.addEventListener("change", (event) => handleFiles(event.target.files));
els.loadDemoButton.addEventListener("click", loadDefaultOutput);

els.video.addEventListener("loadedmetadata", () => {
  state.duration = els.video.duration || 0;
  render();
});
els.video.addEventListener("timeupdate", renderPlayback);
els.video.addEventListener("durationchange", () => {
  state.duration = els.video.duration || 0;
  render();
});

els.timeline.addEventListener("click", (event) => {
  const rect = els.timeline.getBoundingClientRect();
  const ratio = (event.clientX - rect.left) / rect.width;
  seekTo(ratio * state.duration, true);
});

els.filters.forEach((button) => {
  button.addEventListener("click", () => {
    state.filter = button.dataset.filter;
    els.filters.forEach((item) => item.classList.toggle("active", item === button));
    renderReviewList();
  });
});

["dragenter", "dragover"].forEach((name) => {
  els.dropZone.addEventListener(name, (event) => {
    event.preventDefault();
    els.dropZone.classList.add("is-dragging");
  });
});

["dragleave", "drop"].forEach((name) => {
  els.dropZone.addEventListener(name, (event) => {
    event.preventDefault();
    els.dropZone.classList.remove("is-dragging");
  });
});

els.dropZone.addEventListener("drop", (event) => {
  handleFiles(event.dataTransfer.files);
});

window.addEventListener("keydown", (event) => {
  if (event.target.matches("input, textarea")) return;
  if (event.key === "ArrowLeft") seekTo((els.video.currentTime || 0) - 3);
  if (event.key === "ArrowRight") seekTo((els.video.currentTime || 0) + 3);
});

render();
