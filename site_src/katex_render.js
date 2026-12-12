const fs = require('node:fs');
const katex = require('./vendor/katex/katex.min.js');

const formulas = JSON.parse(fs.readFileSync(0, 'utf8'));
const rendered = formulas.map(({tex, display}) => katex.renderToString(tex, {
  displayMode: display,
  throwOnError: false,
  output: 'htmlAndMathml',
}));
process.stdout.write(JSON.stringify(rendered));
