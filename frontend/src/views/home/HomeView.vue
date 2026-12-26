<script setup>
import { onMounted, ref } from 'vue'
import { ArrowUpRight, FileText, Microscope } from '@lucide/vue'
import http from '@/js/http/api.js'

const stats = ref(null)
const statsStatus = ref('loading')

const researchExample = [
  '用哪些指标衡量校园热岛？',
  '树荫和地面材料分别怎样影响步行舒适度？',
  '其他校园采取过哪些降温措施？',
]

const researchSteps = [
  {
    title: '把主题拆成问题',
    description: '输入感兴趣的主题，查看研究助手拟定的大纲和子任务。你可以提出修改意见，再确认方案。',
  },
  {
    title: '用资料梳理现状',
    description: '按方案检索论文和网页资料，整理成带参考文献的报告，方便回看依据。',
  },
  {
    title: '找到下一步方向',
    description: '通过报告导读了解值得继续追问的问题，并在适用时查看学习路线。',
  },
]

onMounted(async () => {
  try {
    const { data } = await http.get('/api/plaza/stats/today')
    if (data?.success && data.data) {
      stats.value = data.data
      statsStatus.value = 'ready'
    } else {
      statsStatus.value = 'error'
    }
  } catch {
    statsStatus.value = 'error'
  }
})
</script>

<template>
  <main class="home-page mx-auto w-full max-w-6xl flex-1 px-5 pb-16 sm:px-8 lg:px-12">
    <section class="home-hero" aria-labelledby="home-title">
      <div class="home-intro">
        <p class="home-brand">AceResearch 研思</p>
        <h1 id="home-title">从感兴趣的主题<br />找到研究方向</h1>
        <p class="home-description">
          不知道从哪里开始研究？研思帮你梳理可探索的问题、制定研究方案，再结合论文和报告找到下一步的思路。
        </p>
        <div class="flex flex-wrap items-center gap-3">
          <RouterLink class="btn home-primary" :to="{ name: 'chat-index' }">
            进入研究工作台
            <ArrowUpRight class="size-4" aria-hidden="true" />
          </RouterLink>
          <RouterLink class="btn home-secondary" :to="{ name: 'plaza-index' }">
            浏览报告广场
          </RouterLink>
        </div>
      </div>

      <figure class="home-example">
        <figcaption class="example-caption">研究方案示例</figcaption>
        <blockquote class="example-topic">如何缓解夏季校园热岛？</blockquote>
        <ol class="example-questions">
          <li v-for="question in researchExample" :key="question">{{ question }}</li>
        </ol>
      </figure>
    </section>

    <section class="home-stats" aria-label="今日统计" :aria-busy="statsStatus === 'loading'">
      <dl class="home-stats-grid">
        <div class="home-stat">
          <FileText class="stat-icon" aria-hidden="true" />
          <dt>今日发布报告</dt>
          <dd>{{ stats?.published_reports_today ?? '—' }}</dd>
        </div>
        <div class="home-stat">
          <Microscope class="stat-icon" aria-hidden="true" />
          <dt>今日研究次数</dt>
          <dd>{{ stats?.researches_today ?? '—' }}</dd>
        </div>
      </dl>
      <p v-if="statsStatus === 'error'" class="stats-message" role="status">暂时无法获取今日统计。</p>
    </section>

    <section class="home-workflow" aria-labelledby="workflow-title">
      <h2 id="workflow-title">研思怎样帮你开展研究</h2>
      <ol class="workflow-steps">
        <li v-for="(step, index) in researchSteps" :key="step.title" class="workflow-step">
          <span class="step-number" aria-hidden="true">0{{ index + 1 }}</span>
          <div>
            <h3>{{ step.title }}</h3>
            <p>{{ step.description }}</p>
          </div>
        </li>
      </ol>
    </section>
  </main>
</template>

<style scoped>
.home-page {
  --home-accent: #21605a;
  --home-ink: #183b36;
  --home-paper: #edf5f2;
  --home-rule: #bfd6d0;
  --home-on-accent: #fff;
}

:global(html[data-theme="dark"] .home-page) {
  --home-accent: #99d7ca;
  --home-ink: #d7eee8;
  --home-paper: #20352f;
  --home-rule: #476a61;
  --home-on-accent: #183b36;
}

.home-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  align-items: center;
  gap: clamp(2rem, 6vw, 5rem);
  padding-block: clamp(3rem, 8vw, 6.5rem) clamp(2.5rem, 6vw, 4.5rem);
}

.home-brand {
  margin-bottom: 1rem;
  color: var(--home-accent);
  font-size: 0.92rem;
  font-weight: 700;
}

.home-intro h1 {
  font-family: "Noto Serif SC", "Source Han Serif SC", "Songti SC", SimSun, serif;
  font-size: clamp(2.25rem, 5vw, 4rem);
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.04em;
}

.home-description {
  max-width: 29rem;
  margin-block: 1.3rem 1.75rem;
  color: color-mix(in oklab, var(--color-base-content) 78%, var(--color-base-100));
  line-height: 1.85;
}

.home-primary,
.home-secondary {
  min-height: 2.75rem;
  box-shadow: none;
}

.home-primary {
  border-color: var(--home-accent);
  background: var(--home-accent);
  color: var(--home-on-accent);
}

.home-primary:hover {
  border-color: var(--home-ink);
  background: var(--home-ink);
}

.home-secondary {
  border-color: var(--home-rule);
  background: var(--color-base-100);
  color: var(--color-base-content);
}

.home-secondary:hover {
  border-color: var(--home-accent);
  background: var(--home-paper);
}

.home-primary:focus-visible,
.home-secondary:focus-visible {
  outline: 2px solid var(--home-accent);
  outline-offset: 3px;
}

.home-example {
  margin: 0;
  padding: clamp(1.25rem, 3.5vw, 2.5rem);
  border: 1px solid var(--home-rule);
  border-inline-start: 4px solid var(--home-accent);
  border-radius: 0 1rem 1rem 0;
  background: var(--home-paper);
  color: var(--home-ink);
}

.example-caption {
  color: var(--home-accent);
  font-size: 0.8rem;
  font-weight: 700;
}

.example-topic {
  margin-block: 0.7rem 1.5rem;
  font-size: clamp(1.25rem, 2.6vw, 1.8rem);
  font-weight: 700;
  line-height: 1.45;
}

.example-questions {
  padding-inline-start: 1.5rem;
  border-top: 1px solid var(--home-rule);
  list-style: decimal;
  font-size: 0.92rem;
  line-height: 1.6;
}

.example-questions li {
  padding: 0.75rem 0.25rem;
  border-bottom: 1px solid var(--home-rule);
}

.example-questions li::marker {
  color: var(--home-accent);
  font-weight: 700;
}

.home-stats {
  border-block: 1px solid var(--home-rule);
}

.home-stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.home-stat {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: 0.75rem;
  padding: 1.15rem clamp(0.75rem, 2.8vw, 1.75rem);
}

.home-stat + .home-stat {
  border-inline-start: 1px solid var(--home-rule);
}

.stat-icon {
  width: 1.2rem;
  height: 1.2rem;
  color: var(--home-accent);
}

.home-stat dt {
  font-size: 0.88rem;
  font-weight: 600;
}

.home-stat dd {
  font-size: clamp(1.4rem, 3.5vw, 2rem);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.stats-message {
  padding: 0 0.75rem 0.7rem;
  color: var(--color-base-content);
  font-size: 0.82rem;
  text-align: center;
}

.home-workflow {
  padding-top: clamp(2.5rem, 6vw, 4rem);
}

.home-workflow h2 {
  margin-bottom: 1.25rem;
  font-size: 1.3rem;
  font-weight: 700;
}

.workflow-steps {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: clamp(1rem, 3vw, 2rem);
}

.workflow-step {
  display: flex;
  gap: 0.75rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--home-rule);
}

.step-number {
  color: var(--home-accent);
  font-size: 0.82rem;
  font-weight: 700;
  line-height: 1.9;
}

.workflow-step h3 {
  margin-bottom: 0.35rem;
  font-size: 1rem;
  font-weight: 700;
}

.workflow-step p {
  color: color-mix(in oklab, var(--color-base-content) 78%, var(--color-base-100));
  font-size: 0.9rem;
  line-height: 1.75;
}

@media (max-width: 48rem) {
  .home-hero,
  .workflow-steps {
    grid-template-columns: minmax(0, 1fr);
  }

  .home-hero {
    gap: 1.75rem;
  }
}

@media (max-width: 32rem) {
  .home-stat {
    grid-template-columns: auto 1fr;
    gap: 0.25rem 0.5rem;
  }

  .home-stat dd {
    grid-column: 2;
  }
}
</style>
