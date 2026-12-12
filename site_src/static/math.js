/* Fallback for builds without Node. Both deferred scripts run in order. */
(function () {
  if (!window.katex) return;
  const skip = 'code,pre,script,style,textarea,template,noscript';
  const delimiters = /(?<!\\)(?:\\\[([\s\S]*?)\\\]|\\\(([\s\S]*?)\\\))/g;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const nodes = [];
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.parentElement.closest(skip) && /\\[[(]/.test(node.data)) nodes.push(node);
  }
  for (const node of nodes) {
    const fragment = document.createDocumentFragment();
    let end = 0;
    for (const match of node.data.matchAll(delimiters)) {
      const [, block, inline] = match;
      const tex = block ?? inline;
      const span = document.createElement('span');
      span.setAttribute('role', 'math');
      span.setAttribute('aria-label', tex);
      try {
        window.katex.render(tex, span, {displayMode: block !== undefined, throwOnError: false, output: 'html'});
      } catch (error) {
        continue;
      }
      fragment.append(node.data.slice(end, match.index), span);
      end = match.index + match[0].length;
    }
    if (end) {
      fragment.append(node.data.slice(end));
      node.replaceWith(fragment);
    }
  }
})();
