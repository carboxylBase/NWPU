// ==UserScript==
// @name         章节连播 · 劳动通论
// @namespace    nwpu-local-study
// @version      2.1.0
// @description  按超星课程目录连播。可选在视频弹题中逐次尝试选项，章节测验与验证始终手动处理。
// @match        https://mooc1.chaoxing.com/mycourse/studentstudy*
// @run-at       document-idle
// @noframes
// @grant        none
// ==/UserScript==

(() => {
  'use strict';
  const id = 'nwpu-lesson-player';
  if (window !== window.top || document.getElementById(id)) return;
  const panel = document.createElement('aside');
  panel.id = id;
  panel.style.cssText = 'position:fixed;right:14px;bottom:16px;z-index:998;width:205px;padding:12px;' +
    'box-sizing:border-box;background:#122c40;color:#fff;border-radius:12px;text-align:left;' +
    'box-shadow:0 4px 18px #11283a38;font:13px/1.55 system-ui,sans-serif';
  const title = document.createElement('strong');
  title.textContent = '视频连播';
  const status = document.createElement('div');
  status.setAttribute('role', 'status');
  status.style.cssText = 'margin:5px 0 9px;color:#deebf6;font-size:12px';
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.style.cssText = 'width:100%;padding:7px;border:0;border-radius:7px;color:#082f38;' +
    'background:#8ce8d1;cursor:pointer;font:600 13px system-ui,sans-serif';
  const label = document.createElement('label');
  label.style.cssText = 'display:block;cursor:pointer;margin-top:7px;font-size:12px';
  const auto = document.createElement('input');
  auto.type = 'checkbox';
  auto.autocomplete = 'off';
  auto.style.cssText = 'vertical-align:middle;margin:0 5px 2px 0;accent-color:#8ce8d1';
  label.append(auto, '自动尝试视频选择题');
  const warning = document.createElement('div');
  warning.textContent = '会逐次提交，答错可能计分。';
  warning.style.cssText = 'font-size:12px;color:#ffda95';
  panel.append(title, label, warning, status, toggle);
  document.body.append(panel);

  const say = text => {
    if (status.textContent !== text) status.textContent = text;
  };
  const visible = el => !!el?.getClientRects().length &&
    el.ownerDocument.defaultView.getComputedStyle(el).visibility === 'visible';
  const hasVisible = (doc, selector) => [...doc.querySelectorAll(selector)].some(visible);
  const chapterId = () => document.getElementById('chapterIdid')?.value;
  const number = row => row.querySelector('.posCatalog_sbar')?.textContent.trim() || '';

  const quizSelector = '.ans-videoquiz,.ans-videoquiz-title,#videoquiz-submit,#videoquiz-continue';
  function interruption(doc, player = false) {
    if (doc.getElementById('chapterFaceState') ||
        hasVisible(doc, '#chapterVideoFaceMaskDiv,#chapterVideoFaceQrMaskDiv,#chapterVerificationCode,' +
          '#validate,.ans-captcha,.faceCollectStartPop1,.faceLogProgressPop1')) {
      return '需要本人验证。完成后可重新开启。';
    }
    if (!player && hasVisible(doc, quizSelector)) {
      return '有视频题，请手动完成后重新开启。';
    }
    if (hasVisible(doc, 'dialog[open],[role="dialog"],[role="alertdialog"],[aria-modal="true"],' +
        '.maskDiv,.AlertCon02,.layui-layer-dialog,.vjs-modal-dialog:not(.vjs-hidden)')) {
      return '页面有提示，请处理后重新开启。';
    }
    return '';
  }

  // 只查看课程卡片和它的播放器，避免误选笔记、录制或其他控件里的媒体。
  function inspectPlayer() {
    const selected = document.querySelectorAll('#prev_tab li.active, #prev_tab li[aria-selected="true"]');
    const tab = selected[0];
    const name = (tab?.title || tab?.querySelector('.spanText')?.textContent || '').trim();
    if (name && (!name.includes('视频') || /测验|作业|考试/.test(name))) {
      return { error: '当前是「' + name + '」，请手动处理。' };
    }
    const cardFrame = document.getElementById('iframe');
    const card = cardFrame?.contentDocument;
    if (!card?.body) return {};
    const frames = [...card.querySelectorAll('iframe.ans-insertvideo-online,.videoContainer iframe')];
    if (frames.length > 1) return { error: '本节有多个视频，请手动选择。' };
    const player = frames.length ? frames[0].contentDocument : card;
    const error = interruption(card) || (player && player !== card && interruption(player, true));
    if (error) return { error };
    const video = player?.querySelector('video#video_html5_api, #video video, video.vjs-tech');
    if (!video || !visible(video) || !(video.currentSrc || video.src || video.querySelector('source[src]'))) {
      return {};
    }
    if (video.error) return { error: '视频加载失败，请检查播放器。' };
    let quiz;
    if (hasVisible(player, quizSelector)) {
      // 仅识别当前视频帧中由播放器时间轴渲染的一道题。绝不在整页搜索提交按钮。
      const roots = [...player.querySelectorAll('#video .ans-timelineobjects .ans-videoquiz')].filter(visible);
      if (!auto.checked || selected.length !== 1 || name !== '视频' || !visible(cardFrame) ||
          !frames[0]?.matches('.ans-insertvideo-online') ||
          !visible(frames[0]) || roots.length !== 1 || roots[0].closest('#video') !== video.closest('#video')) {
        return { error: '有视频题，请手动完成后重新开启。' };
      }
      quiz = roots[0];
    }
    return { video, quiz, job: card.querySelector('.ans-job-icon.ans-job-video') };
  }

  let run, timer;
  function releaseQuiz() {
    const q = run?.quiz;
    if (!q) return;
    q.observer?.disconnect();
    q.root.removeEventListener('click', manualAnswer, true);
    run.quiz = null;
  }

  function manualAnswer(event) {
    if (event.isTrusted) stop('已切换为手动作答。完成后可重新开启。');
  }

  function stop(message) {
    clearInterval(timer);
    releaseQuiz();
    run?.video?.removeEventListener('ended', onEnded);
    run = null;
    toggle.textContent = '开始连播';
    say(message);
  }

  function onEnded(event) {
    if (!event.isTrusted || event.target !== run?.video || !event.target.ended || run.endedAt) return;
    run.endedAt = Date.now();
    say('本段已播完，3 秒后检查任务点。');
  }

  function watch(video, quiz) {
    if (video.ended) return stop('本段已经结束，请选择要播放的视频。');
    run.video = video;
    run.startedAt = Date.now();
    video.addEventListener('ended', onEnded);
    if (quiz) return handleQuiz(quiz);
    say('正在播放，章节测验请另行完成。');
    if (!video.paused) return;
    // 每段只请求播放一次。暂停、自动播放受限时，等待用户亲自继续。
    const manual = () => {
      if (run?.video === video && video.paused && !video.ended) say('请点播放器的播放键，连播会继续。');
    };
    const button = video.ownerDocument.querySelector('.vjs-big-play-button');
    try {
      if (visible(button) && !button.disabled) button.click();
      else video.play().catch(manual);
    } catch { manual(); }
  }

  const usable = el => visible(el) && !el.matches(':disabled,[disabled],[aria-disabled="true"],.disabled') &&
    el.ownerDocument.defaultView.getComputedStyle(el).pointerEvents !== 'none';

  // 单选逐项尝试。多选按勾选数量从少到多，限制组合规模。
  function* choices(count, multi) {
    if (!multi) {
      for (let i = 0; i < count; i++) yield [i];
      return;
    }
    for (let size = 2; size <= count; size++) {
      for (let mask = 3; mask < 2 ** count; mask++) {
        const indices = [];
        for (let i = 0; i < count; i++) if (mask & (1 << i)) indices.push(i);
        if (indices.length === size) yield indices;
      }
    }
  }

  function nextChoice(root, kind, inputs) {
    // 回看后选项可能重新排序。按题干和选项文字识别，忽略 A、B 等序号。
    const names = inputs.map(input => (input.closest('label')?.textContent || '')
      .trim().replace(/^(?:[A-Z]|\d+)\s*[、.．]\s*/i, ''));
    const stem = root.querySelector('.tkItem_title')?.textContent.trim();
    const key = JSON.stringify([kind, stem, [...names].sort()]);
    run.attempts ??= new Map();
    if (!run.attempts.has(key)) run.attempts.set(key, new Set());
    const tried = run.attempts.get(key);
    const unique = names.every(Boolean) && new Set(names).size === names.length;
    for (const indices of choices(inputs.length, kind === '多选题')) {
      const choice = JSON.stringify(unique ? indices.map(i => names[i]).sort() : indices);
      if (tried.has(choice)) continue;
      tried.add(choice);
      return indices;
    }
  }

  function handleQuiz(root) {
    const find = selector => root.querySelector(selector);
    const kind = find('.tkTopic_title')?.textContent.trim();
    const multi = kind === '多选题';
    const inputs = [...root.querySelectorAll('.tkItem_ul .ans-videoquiz-opt input[name="ans-videoquiz-opt"]')];
    const buttons = find('.tkTopic_oper');
    if ((!multi && kind !== '单选题') || !buttons || inputs.length < 2 || (multi && inputs.length > 5) ||
        inputs.some(input => input.type !== (multi ? 'checkbox' : 'radio'))) {
      return stop('仅支持视频单选及最多 5 个选项的多选，请手动处理本题。');
    }
    const now = Date.now();
    if (run.quiz?.root !== root) {
      releaseQuiz();
      run.quiz = { root, until: now + 20000, next: now + 1500 };
      root.addEventListener('click', manualAnswer, true);
      say('发现视频' + kind + '，即将尝试。可随时停止。');
    }
    const q = run.quiz;
    if (now > q.until) return stop('未等到明确的答题结果，请手动核对。');
    if (q.leaving || now < q.next || visible(find('#videoquiz-submitting'))) return;

    const submit = buttons.querySelector('#videoquiz-submit');
    const proceed = buttons.querySelector('#videoquiz-continue');
    const back = buttons.querySelector('#knowledgeBack');
    const right = buttons.querySelector('#spanHas');
    const wrong = hasVisible(buttons, '#spanNot,#spanNotBack,#spanNotBackPoint');
    const leave = (button, message) => {
      q.leaving = true;
      say(message);
      button.click();
    };
    if (visible(right) && /答对了|回答正确/.test(right.textContent)) {
      if (usable(proceed)) leave(proceed, '已答对，继续播放。');
      return;
    }
    // 上一次的红字可能一直显示。必须等本次提交出现反馈，不能按轮询频率重复提交。
    if (q.pending) {
      if (!wrong || !q.responded) return;
      q.observer.disconnect();
      q.pending = false;
    }
    if (wrong && !usable(submit)) {
      if (usable(back)) return leave(back, '按题目要求回看，重新出现后再尝试。');
      const rewind = buttons.querySelector('#spanNotBack');
      if (visible(rewind) && /回看/.test(rewind.textContent) && usable(proceed)) {
        return leave(proceed, '按播放器提示回看。');
      }
      return stop('答错后没有再次提交的入口，请手动处理。');
    }
    if (!usable(submit) || inputs.some(input => !usable(input))) return;
    const candidate = nextChoice(root, kind, inputs);
    if (!candidate) return stop('可选答案已试完，请手动核对题目。');
    const matches = (input, i) => input.checked === candidate.includes(i);
    inputs.forEach((input, i) => {
      if (!matches(input, i) && (multi || candidate.includes(i))) input.click();
    });
    if (!inputs.every(matches) || !usable(submit) || !root.isConnected) {
      return stop('未能确认所选选项，请手动处理。');
    }
    q.pending = true;
    q.responded = false;
    q.next = now + 2200;
    q.until = now + 20000;
    q.observer = new MutationObserver(changes => {
      if (changes.some(change => ['spanNot', 'spanNotBack', 'spanNotBackPoint'].includes(change.target.id) ||
          (change.target.id === 'videoquiz-submitting' && /display:\s*block/.test(change.oldValue)))) {
        q.responded = true;
      }
    });
    q.observer.observe(buttons, { subtree: true, childList: true, attributes: true, attributeOldValue: true,
      attributeFilter: ['style', 'class', 'hidden'] });
    say('已尝试第 ' + candidate.map(i => i + 1).join('、') + ' 项，等待判题。');
    submit.click();
  }

  function advance(job) {
    const elapsed = Date.now() - run.endedAt;
    if (elapsed < 3000) return;
    if (job && !job.parentElement.classList.contains('ans-job-finished') &&
        job.getAttribute('aria-label') !== '任务点已完成') {
      if (elapsed > 20000) return stop('页面尚未确认视频任务完成，请核对进度。');
      return say('等待平台确认视频任务完成…');
    }

    // 此页的“下一节”先切换卡片，会进入章节测验。按目录取紧邻的小节，保留未做的测验。
    const rows = [...document.querySelectorAll('#coursetree .posCatalog_select:not(.firstLayer)')];
    const i = rows.findIndex(row => row.id === 'cur' + run.chapter);
    if (i < 0 || !rows[i].classList.contains('posCatalog_active')) return stop('无法确认当前目录位置。');
    const next = rows[i + 1];
    if (!next) return stop('已到目录末尾。请核对视频和测验。');
    const link = next.querySelector('.posCatalog_name');
    if (!/^cur\d+$/.test(next.id) || !link?.hasAttribute('onclick') ||
        link.closest('[aria-disabled="true"],[disabled],.locked,.disabled') ||
        getComputedStyle(link).pointerEvents === 'none') {
      return stop('下一节不可用，请检查课程目录。');
    }
    const name = link.title.trim();
    if (/^(阅读|调查问卷|章节测验|考试|作业)$/.test(name)) return stop('下一节是「' + name + '」，视频连播结束。');
    run.video.removeEventListener('ended', onEnded);
    run = { chapter: next.id.slice(3), from: run.chapter, previous: run.video, deadline: Date.now() + 30000 };
    say('正在打开 ' + number(next) + ' ' + name + '…');
    link.click();
  }

  // 目录点击会异步替换 #mainid，地址栏可能还停在最初的小节。
  function tick() {
    if (!run) return;
    const prompt = interruption(document);
    if (prompt) return stop(prompt);
    if (document.hidden) return say('请回到课程页继续观看。');
    const current = chapterId();
    if (!run.video && Date.now() > run.deadline) return stop('未找到新视频，请检查目录或页面提示。');
    if (current !== run.chapter) {
      if (!run.video && run.previous && (!current || current === run.from)) return;
      return stop('章节已手动切换，请在新视频页开启。');
    }
    const { video, job, quiz, error } = inspectPlayer();
    if (error) return stop(error);
    if (!run.video) {
      if (video && video !== run.previous) watch(video, quiz);
      return;
    }
    if (video !== run.video) return stop('播放器已切换，请重新开启。');
    if (quiz) return handleQuiz(quiz);
    releaseQuiz();
    if (run.endedAt) {
      if (!video.ended) return stop('视频已重新播放，自动翻页已取消。');
      return advance(job);
    }
    if (!video.paused) say('正在播放，章节测验请另行完成。');
    else if (Date.now() - run.startedAt > 2500) say('已暂停，手动播放后会继续连播。');
  }

  auto.addEventListener('change', () => {
    if (!auto.checked && run?.quiz) stop('自动尝试已关闭，请手动作答。');
  });
  toggle.addEventListener('click', () => {
    if (run) return stop('连播已关闭，当前视频仍由你控制。');
    const chapter = chapterId();
    if (!chapter) return stop('请先打开课程目录中的视频。');
    run = { chapter, deadline: Date.now() + 30000 };
    toggle.textContent = '停止连播';
    say('正在查找视频…');
    timer = setInterval(tick, 750);
    tick();
  });
  stop('播完后按目录打开下一课。测验需另做。');
})();
