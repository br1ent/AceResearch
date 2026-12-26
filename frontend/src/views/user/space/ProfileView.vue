<script setup>
import AvatarCard from './compoenents/AvatarCard.vue'
import ProfileCard from './compoenents/ProfileCard.vue'
import ApiKeyCard from './compoenents/ApiKeyCard.vue'
</script>

<template>
  <main class="research-surface mx-auto w-full max-w-6xl px-5 pb-16 sm:px-8 lg:px-12">
    <header class="profile-heading">
      <h1>个人中心</h1>
    </header>

    <div class="grid items-start gap-8 md:grid-cols-[minmax(0,0.85fr)_minmax(0,2fr)] lg:gap-12">
      <section class="avatar-panel" aria-labelledby="avatar-heading">
        <h2 id="avatar-heading" class="text-lg font-semibold">头像</h2>
        <AvatarCard />
      </section>

      <div class="flex min-w-0 flex-col gap-9">
        <ProfileCard />
        <ApiKeyCard />
      </div>
    </div>
  </main>
</template>

<style scoped>
.profile-heading {
  margin-bottom: 2rem;
  padding-block: clamp(2.25rem, 6vw, 4rem) 1.4rem;
  border-bottom: 1px solid var(--research-rule);
}

.profile-heading h1 {
  font-family: var(--research-heading-font);
  font-size: clamp(2rem, 5vw, 3.25rem);
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.04em;
}

.avatar-panel {
  display: grid;
  gap: 1.25rem;
  padding: 1.4rem;
  border: 1px solid var(--research-rule);
  border-inline-start: 4px solid var(--research-accent);
  border-radius: 0 1rem 1rem 0;
  background: var(--research-paper);
  color: var(--research-ink);
}

:deep(.profile-rule) {
  border-color: var(--research-rule);
}

:deep(.profile-accent) {
  color: var(--research-accent);
}

:deep(.profile-primary) {
  border-color: var(--research-accent);
  background: var(--research-accent);
  color: var(--research-on-accent);
  box-shadow: none;
}

:deep(.profile-primary:hover:not(:disabled)) {
  border-color: var(--research-ink);
  background: var(--research-ink);
}

:deep(:is(button, input, a):focus-visible) {
  outline: 2px solid var(--research-accent);
  outline-offset: 2px;
}
</style>
