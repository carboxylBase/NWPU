// ==UserScript==
// @name         章节连播 · 劳动通论
// @namespace    nwpu-local-study
// @version      2.0.0
// @description  在超星视频页手动开启。视频播完后按课程目录连播，测验与验证由本人处理。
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
  panel.append(title, status, toggle);
  document.body.append(panel);

  const say = text => {
    if (status.textContent !== text) status.textContent = text;
  };
  const visible = el => !!el?.getClientRects().length &&
    el.ownerDocument.defaultView.getComputedStyle(el).visibility === 'visible';
  const hasVisible = (doc, selector) => [...doc.querySelectorAll(selector)].some(visible);
  const chapterId = () => document.getElementById('chapterIdid')?.value;
  const number = row => row.querySelector('.posCatalog_sbar')?.textContent.trim() || '';

  function interruption(doc) {
    if (doc.getElementById('chapterFaceState') ||
        hasVisible(doc, '#chapterVideoFaceMaskDiv,#chapterVideoFaceQrMaskDiv,#chapterVerificationCode,' +
          '#validate,.ans-captcha,.faceCollectStartPop1,.faceLogProgressPop1')) {
      return '需要本人验证。完成后可重新开启。';
    }
    if (hasVisible(doc, '.ans-videoquiz,.ans-videoquiz-title,#videoquiz-submit,#videoquiz-continue')) {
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
    const tab = document.querySelector('#prev_tab li.active, #prev_tab li[aria-selected="true"]');
    const name = (tab?.title || tab?.querySelector('.spanText')?.textContent || '').trim();
    if (name && (!name.includes('视频') || /测验|作业|考试/.test(name))) {
      return { error: '当前是「' + name + '」，请手动处理。' };
    }
    const card = document.getElementById('iframe')?.contentDocument;
    if (!card?.body) return {};
    const frames = [...card.querySelectorAll('iframe.ans-insertvideo-online,.videoContainer iframe')];
    if (frames.length > 1) return { error: '本节有多个视频，请手动选择。' };
    const player = frames.length ? frames[0].contentDocument : card;
    const error = interruption(card) || (player && player !== card && interruption(player));
    if (error) return { error };
    const video = player?.querySelector('video#video_html5_api, #video video, video.vjs-tech');
    if (!video || !visible(video) || !(video.currentSrc || video.src || video.querySelector('source[src]'))) {
      return {};
    }
    if (video.error) return { error: '视频加载失败，请检查播放器。' };
    return { video, job: card.querySelector('.ans-job-icon.ans-job-video') };
  }

  let run, timer;
  function stop(message) {
    clearInterval(timer);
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

  function watch(video) {
    if (video.ended) return stop('本段已经结束，请选择要播放的视频。');
    run.video = video;
    run.startedAt = Date.now();
    video.addEventListener('ended', onEnded);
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
    const { video, job, error } = inspectPlayer();
    if (error) return stop(error);
    if (!run.video) {
      if (video && video !== run.previous) watch(video);
      return;
    }
    if (video !== run.video) return stop('播放器已切换，请重新开启。');
    if (run.endedAt) {
      if (!video.ended) return stop('视频已重新播放，自动翻页已取消。');
      return advance(job);
    }
    if (!video.paused) say('正在播放，章节测验请另行完成。');
    else if (Date.now() - run.startedAt > 2500) say('已暂停，手动播放后会继续连播。');
  }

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
