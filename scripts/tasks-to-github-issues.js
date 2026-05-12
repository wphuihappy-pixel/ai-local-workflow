#!/usr/bin/env node
/**
 * tasks-to-github-issues.js
 * 读取 tasks.md，生成 GitHub Issues
 *
 * 用法：node tasks-to-github-issues.js --token <GH_TOKEN> --repo <owner/repo> --file <tasks.md>
 *
 * 环境变量：GITHUB_TOKEN 也可以，直接设置 token 就不需要 --token 参数
 */

const https = require('https');

const GITHUB_API = 'api.github.com';

// ── CLI ────────────────────────────────────────────────────────────────

const args = process.argv.slice(2).reduce((acc, arg, i, arr) => {
  if (arg.startsWith('--')) {
    const key = arg.slice(2);
    acc[key] = arr[i + 1] && !arr[i + 1].startsWith('--') ? arr[i + 1] : true;
  }
  return acc;
}, {});

const token  = args.token  || process.env.GITHUB_TOKEN;
const repo   = args.repo   || args.repository;
const file   = args.file   || 'tasks.md';
const dryRun = args['dry-run'] || false;
const labelPrefix = args['label-prefix'] || 'type';

if (!token) {
  console.error('❌  Missing --token 或 GITHUB_TOKEN 环境变量');
  console.error('   用法: node tasks-to-github-issues.js --token <token> --repo <owner/repo> --file tasks.md');
  process.exit(1);
}
if (!repo) {
  console.error('❌  Missing --repo');
  console.error('   用法: node tasks-to-github-issues.js --token <token> --repo <owner/repo>');
  process.exit(1);
}

main({ token, repo, file, dryRun, labelPrefix });

// ── Core ────────────────────────────────────────────────────────────────

async function main({ token, repo, file, dryRun, labelPrefix }) {
  const tasks = parseTasksFile(file);
  console.log(`📋 读取 ${file}，共 ${tasks.length} 个任务\n`);

  // 创建标签（如果不存在）
  const labels = collectLabels(tasks);
  await ensureLabels({ token, repo, labels });

  // 创建 Issues
  for (const task of tasks) {
    if (dryRun) {
      console.log(`[DRY-RUN] Would create: ${task.number} ${task.title}`);
      continue;
    }
    try {
      await createIssue({ token, repo, task, labelPrefix });
      console.log(`✅  #${task.number} 已创建: ${task.title}`);
      await sleep(500); // 避免 API 限流
    } catch (err) {
      console.error(`❌  #${task.number} 创建失败: ${err.message}`);
    }
  }

  console.log('\n🎉 完成！');
}

// ── Parser ──────────────────────────────────────────────────────────────

function parseTasksFile(filePath) {
  const fs = require('fs');
  const content = fs.readFileSync(filePath, 'utf-8');
  const lines = content.split('\n');

  const tasks = [];
  let currentPhase = '';

  for (const line of lines) {
    const phaseMatch = line.match(/^##\s+(.+)/);
    if (phaseMatch) {
      currentPhase = phaseMatch[1].trim();
      continue;
    }

    const taskMatch = line.match(/^-\s+\[x\]\s+(\d+\.\d+)\s+(.+)/);
    if (taskMatch) {
      const number = taskMatch[1];
      const title  = taskMatch[2].trim();
      const bodyLines = [];
      let done = false;

      // 跳过 _Requirements / _Boundary 等元行，构建 body
      tasks.push({ number, title, phase: currentPhase, body: '' });
    }
  }

  // 二次遍历：收集 body 和 phase 信息
  let taskIndex = -1;
  for (const line of lines) {
    const phaseMatch = line.match(/^##\s+(.+)/);
    if (phaseMatch) {
      currentPhase = phaseMatch[1].trim();
      continue;
    }

    const taskMatch = line.match(/^-\s+\[ \]\s+(\d+\.\d+)\s+(.+)/);
    if (taskMatch) {
      taskIndex++;
      tasks[taskIndex].number = taskMatch[1];
      tasks[taskIndex].title  = taskMatch[2].trim();
      tasks[taskIndex].phase   = currentPhase;
      tasks[taskIndex].labels  = [];
      tasks[taskIndex].body    = [];
      continue;
    }

    if (taskIndex >= 0 && tasks[taskIndex]) {
      const reqMatch = line.match(/^  - _Requirements:\s*(.+)/);
      const bndMatch = line.match(/^  - _Boundary:\s*(.+)/);

      if (line.trim() === '') {
        // 空行，忽略
      } else if (reqMatch) {
        tasks[taskIndex].requirements = reqMatch[1].trim();
      } else if (bndMatch) {
        tasks[taskIndex].boundary = bndMatch[1].trim();
      } else if (line.startsWith('  - ')) {
        tasks[taskIndex].body.push(line.replace(/^  - /, '').trim());
      }
    }
  }

  return tasks.filter(t => t.title);
}

function collectLabels(tasks) {
  const labelSet = new Set();
  for (const task of tasks) {
    // 从 phase 提取标签（如 "Phase 1: Foundation" → "phase-1"）
    if (task.phase) {
      const clean = task.phase.replace(/[^a-zA-Z0-9]/g, '-').toLowerCase();
      labelSet.add(clean);
    }
    // 从 requirement 编号提取
    if (task.requirements) {
      const nums = task.requirements.match(/\d+/g) || [];
      nums.forEach(n => labelSet.add(`req-${n}`));
    }
  }
  return Array.from(labelSet);
}

// ── GitHub API ──────────────────────────────────────────────────────────

async function createIssue({ token, repo, task, labelPrefix }) {
  const labels = [];
  if (task.phase) {
    labels.push(task.phase.replace(/[^a-zA-Z0-9]/g, '-').toLowerCase());
  }
  if (task.requirements) {
    const nums = task.requirements.match(/\d+/g) || [];
    nums.forEach(n => labels.push(`req-${n}`));
  }

  const body = [
    task.body.length ? task.body.join('\n') + '\n' : '',
    task.boundary ? `**Boundary:** ${task.boundary}` : '',
    task.requirements ? `\n**Requirements:** ${task.requirements}` : '',
    `\n---\n*Task ${task.number}*`,
  ].filter(Boolean).join('\n');

  const payload = JSON.stringify({
    title: `[${task.number}] ${task.title}`,
    body,
    labels,
  });

  return ghRequest({
    token,
    method: 'POST',
    path: `/repos/${repo}/issues`,
    body: payload,
  });
}

async function ensureLabels({ token, repo, labels }) {
  if (dryRun) return;
  for (const label of labels) {
    try {
      const color = stringToColor(label);
      await ghRequest({
        token,
        method: 'POST',
        path: `/repos/${repo}/labels`,
        body: JSON.stringify({ name: label, color }),
      });
    } catch (_) {
      // 标签已存在，忽略
    }
    await sleep(300);
  }
}

function ghRequest({ token, method, path, body }) {
  return new Promise((resolve, reject) => {
    const url = new URL(`https://${GITHUB_API}${path}`);
    const options = {
      hostname: url.hostname,
      path: url.pathname,
      method,
      headers: {
        'Authorization': `Bearer ${token}`,
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'tasks-to-github-issues',
        ...(body ? { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) } : {}),
      },
    };

    const req = https.request(url, options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        if (res.statusCode === 201 || res.statusCode === 200 || res.statusCode === 422) {
          try { resolve(JSON.parse(data)); }
          catch (_) { resolve(data); }
        } else {
          reject(new Error(`HTTP ${res.statusCode}: ${data}`));
        }
      });
    });

    req.on('error', reject);
    if (body) req.write(body);
    req.end();
  });
}

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

function stringToColor(str) {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash);
  }
  const c = (hash & 0xFFFFFF).toString(16).toUpperCase();
  return c.padStart(6, '0');
}