<script setup>
// 입력하는 즉시 서식이 보이는 본문 편집기 (Tiptap)
// 저장 형식은 기존과 같은 Markdown이라 예전 글도 그대로 열린다.
// 크기를 조절한 이미지만 <img src="고유이름" width="..."> 로 저장된다.
import { ref, watch, nextTick, onBeforeUnmount } from 'vue'
import { useEditor, EditorContent } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Image from '@tiptap/extension-image'
import { Markdown } from '@tiptap/markdown'
import { Placeholder } from '@tiptap/extensions'
import { Bold, Italic, Underline, Strikethrough, Link, Heading2, List, ListOrdered, Quote, Check, Unlink, X } from 'lucide-vue-next'
import { IMAGE_BASE, resolveImageNames, stripImageBase } from '../markdown'

const props = defineProps({
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue'])

const escapeAttr = (value) =>
  String(value ?? '').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;')

const PostImage = Image.extend({
  addAttributes() {
    return {
      ...this.parent?.(),
      width: {
        default: null,
        parseHTML: (element) => {
          const width = parseInt(element.getAttribute('width'), 10)
          return Number.isFinite(width) ? width : null
        },
      },
      // 높이는 저장하지 않음: 너비만 정하고 비율은 이미지 그대로
      height: { default: null, parseHTML: () => null, renderHTML: () => ({}) },
    }
  },
  renderMarkdown(node) {
    const { src = '', alt = '', width } = node.attrs
    if (width) return `<img src="${escapeAttr(src)}" alt="${escapeAttr(alt)}" width="${Math.round(width)}">`
    return `![${alt || ''}](${src})`
  },
}).configure({
  resize: {
    enabled: true,
    directions: ['bottom-left', 'bottom-right'],
    minWidth: 80,
    alwaysPreserveAspectRatio: true,
  },
})

// 마지막으로 부모에게 보낸 값: 부모가 같은 값을 돌려줄 때 편집기를 다시 채우지 않기 위해
let lastEmitted = props.modelValue

const editor = useEditor({
  content: resolveImageNames(props.modelValue || ''),
  contentType: 'markdown',
  extensions: [
    StarterKit.configure({
      heading: { levels: [1, 2, 3] },
      link: { openOnClick: false, autolink: true, defaultProtocol: 'https' },
    }),
    PostImage,
    Placeholder.configure({ placeholder: () => props.placeholder }),
    Markdown.configure({ markedOptions: { breaks: true, gfm: true } }),
  ],
  onUpdate: ({ editor }) => {
    const markdown = editor.isEmpty ? '' : stripImageBase(editor.getMarkdown())
    lastEmitted = markdown
    emit('update:modelValue', markdown)
  },
})

// 임시저장·수정할 글을 나중에 불러오면 편집기 내용을 바꿈
watch(
  () => props.modelValue,
  (value) => {
    if (!editor.value || value === lastEmitted) return
    lastEmitted = value
    editor.value.commands.setContent(resolveImageNames(value || ''), {
      contentType: 'markdown',
      emitUpdate: false,
    })
  },
)

onBeforeUnmount(() => editor.value?.destroy())

function run(command) {
  editor.value?.chain().focus()[command]().run()
}

// 링크 입력줄 (브라우저 기본 prompt 대신 테마가 적용되는 입력란)
const linkOpen = ref(false)
const linkUrl = ref('')
const linkInput = ref(null)

function openLinkInput() {
  if (!editor.value) return
  if (linkOpen.value) {
    closeLinkInput()
    return
  }
  linkUrl.value = editor.value.getAttributes('link').href || ''
  linkOpen.value = true
  nextTick(() => linkInput.value?.focus())
}

function closeLinkInput() {
  linkOpen.value = false
  linkUrl.value = ''
  editor.value?.commands.focus()
}

function applyLink() {
  if (!editor.value) return
  const url = linkUrl.value.trim()
  if (!url) {
    removeLink()
    return
  }
  const href = /^[a-z][a-z0-9+.-]*:/i.test(url) ? url : `https://${url}`
  const chain = editor.value.chain().focus()
  if (editor.value.state.selection.empty && !editor.value.isActive('link')) {
    // 선택한 글자가 없으면 주소 자체를 링크 글자로 넣음
    chain.insertContent({ type: 'text', text: href, marks: [{ type: 'link', attrs: { href } }] }).run()
  } else {
    chain.extendMarkRange('link').setLink({ href }).run()
  }
  linkOpen.value = false
  linkUrl.value = ''
}

function removeLink() {
  editor.value?.chain().focus().extendMarkRange('link').unsetLink().run()
  linkOpen.value = false
  linkUrl.value = ''
}

function insertImage(uniqueName, alt = '') {
  editor.value?.chain().focus().setImage({ src: `${IMAGE_BASE}${uniqueName}`, alt }).run()
}

const isActive = (name, attrs) => Boolean(editor.value?.isActive(name, attrs))

defineExpose({ insertImage })
</script>

<template>
  <div class="rich-editor">
    <div class="rich-toolbar">
      <button type="button" title="굵게" aria-label="굵게" :class="{ active: isActive('bold') }" @click="run('toggleBold')">
        <Bold :size="17" />
      </button>
      <button type="button" title="기울임" aria-label="기울임" :class="{ active: isActive('italic') }" @click="run('toggleItalic')">
        <Italic :size="17" />
      </button>
      <button type="button" title="밑줄" aria-label="밑줄" :class="{ active: isActive('underline') }" @click="run('toggleUnderline')">
        <Underline :size="17" />
      </button>
      <button type="button" title="취소선" aria-label="취소선" :class="{ active: isActive('strike') }" @click="run('toggleStrike')">
        <Strikethrough :size="17" />
      </button>
      <button
        type="button"
        title="링크"
        aria-label="링크"
        :aria-expanded="linkOpen"
        :class="{ active: isActive('link') || linkOpen }"
        @click="openLinkInput"
      >
        <Link :size="17" />
      </button>
      <span class="toolbar-divider" aria-hidden="true"></span>
      <button
        type="button"
        title="소제목"
        aria-label="소제목"
        :class="{ active: isActive('heading', { level: 2 }) }"
        @click="editor?.chain().focus().toggleHeading({ level: 2 }).run()"
      >
        <Heading2 :size="17" />
      </button>
      <button type="button" title="글머리 목록" aria-label="글머리 목록" :class="{ active: isActive('bulletList') }" @click="run('toggleBulletList')">
        <List :size="17" />
      </button>
      <button type="button" title="번호 목록" aria-label="번호 목록" :class="{ active: isActive('orderedList') }" @click="run('toggleOrderedList')">
        <ListOrdered :size="17" />
      </button>
      <button type="button" title="인용" aria-label="인용" :class="{ active: isActive('blockquote') }" @click="run('toggleBlockquote')">
        <Quote :size="17" />
      </button>
      <slot name="toolbar-end"></slot>
    </div>
    <form v-if="linkOpen" class="link-bar" @submit.prevent="applyLink">
      <input
        ref="linkInput"
        v-model="linkUrl"
        type="text"
        inputmode="url"
        placeholder="링크 주소 (예: example.com)"
        aria-label="링크 주소"
        @keydown.esc.prevent="closeLinkInput"
      />
      <button type="submit" class="link-apply" title="적용" aria-label="링크 적용">
        <Check :size="16" /> 적용
      </button>
      <button
        v-if="isActive('link')"
        type="button"
        title="링크 지우기"
        aria-label="링크 지우기"
        @click="removeLink"
      >
        <Unlink :size="16" />
      </button>
      <button type="button" title="닫기" aria-label="닫기" @click="closeLinkInput">
        <X :size="16" />
      </button>
    </form>
    <slot name="below-toolbar"></slot>
    <EditorContent :editor="editor" class="rich-content" />
  </div>
</template>

<style scoped>
.rich-toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding: 8px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-bottom: 0;
  border-radius: calc(10px * var(--radius-scale)) calc(10px * var(--radius-scale)) 0 0;
  background: var(--color-bg);
}

.rich-toolbar :deep(button) {
  height: 34px;
  min-width: 34px;
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  cursor: pointer;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.rich-toolbar :deep(button:hover),
.rich-toolbar :deep(button.active) {
  background: var(--color-accent-soft);
  color: var(--color-link);
}

.link-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-bottom: 0;
  background: var(--color-bg);
}

.link-bar input {
  flex: 1;
  min-width: 0;
  height: 34px;
  padding: 0 10px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: 14px;
}

.link-bar input::placeholder {
  color: var(--color-text-subtle);
}

.link-bar input:focus {
  outline: none;
  border-color: var(--color-primary);
}

.link-bar button {
  height: 34px;
  min-width: 34px;
  padding: 0 8px;
  border: 0;
  border-radius: calc(8px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  cursor: pointer;
  font: inherit;
  font-size: 13px;
  border: 0 solid;
  border-image: var(--small-button-frame);
}

.link-bar button:hover {
  background: var(--color-accent-soft);
  color: var(--color-link);
}

.link-bar .link-apply {
  background: var(--color-primary);
  color: var(--color-on-primary);
}

.link-bar .link-apply:hover {
  background: var(--color-primary-hover);
  color: var(--color-on-primary);
}

.toolbar-divider {
  width: 1px;
  height: 20px;
  background: var(--color-border-strong);
  margin: 0 2px;
}

.rich-content :deep(.tiptap) {
  min-height: 300px;
  padding: 14px;
  border: var(--border-width) var(--border-style) var(--color-border-strong);
  border-radius: 0 0 calc(10px * var(--radius-scale)) calc(10px * var(--radius-scale));
  background: var(--color-surface);
  color: var(--color-text);
  line-height: 1.7;
  overflow-wrap: anywhere;
  outline: none;
}

.rich-content :deep(.tiptap:focus) {
  border-color: var(--color-primary);
}

.rich-content :deep(.tiptap p) {
  margin: 0 0 0.6em;
}

.rich-content :deep(.tiptap p.is-editor-empty:first-child::before) {
  content: attr(data-placeholder);
  float: left;
  height: 0;
  color: var(--color-text-subtle);
  pointer-events: none;
}

.rich-content :deep(.tiptap a) {
  color: var(--color-link);
}

.rich-content :deep(.tiptap blockquote) {
  margin: 0.6em 0;
  padding-left: 12px;
  border-left: 3px solid var(--color-border-strong);
  color: var(--color-text-secondary);
}

.rich-content :deep(.tiptap img) {
  display: block;
  max-width: 100%;
  height: auto;
  border-radius: calc(10px * var(--radius-scale));
}

.rich-content :deep(.tiptap img.ProseMirror-selectednode),
.rich-content :deep([data-resize-container].ProseMirror-selectednode img) {
  outline: 2px solid var(--color-primary);
}

/* 이미지 크기 조절 손잡이: 아래 두 모서리 */
.rich-content :deep([data-resize-container]) {
  margin: 12px 0;
  max-width: 100%;
}

.rich-content :deep([data-resize-wrapper]) {
  max-width: 100%;
}

.rich-content :deep([data-resize-handle]) {
  width: 14px;
  height: 14px;
  border: 2px solid var(--color-surface);
  border-radius: 50%;
  background: var(--color-primary);
  opacity: 0;
  transition: opacity 0.15s;
  z-index: 1;
}

.rich-content :deep([data-resize-handle='bottom-right']) {
  cursor: nwse-resize;
  transform: translate(50%, 50%);
}

.rich-content :deep([data-resize-handle='bottom-left']) {
  cursor: nesw-resize;
  transform: translate(-50%, 50%);
}

.rich-content :deep([data-resize-container]:hover [data-resize-handle]),
.rich-content :deep([data-resize-container][data-resize-state='true'] [data-resize-handle]),
.rich-content :deep(.ProseMirror-selectednode [data-resize-handle]) {
  opacity: 1;
}

@media (hover: none) {
  .rich-content :deep([data-resize-handle]) {
    opacity: 1;
  }
}
</style>
