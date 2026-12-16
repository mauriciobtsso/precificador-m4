import js from '@eslint/js';
import globals from 'globals';

export default [
  {
    ignores: ['app/static/vendor/**', '**/*.min.js'],
  },
  {
    files: ['app/**/*.js'],
    languageOptions: {
      ecmaVersion: 2021,
      sourceType: 'script',
      globals: {
        ...globals.browser,
        $: 'readonly',
        bootstrap: 'readonly',
        Chart: 'readonly',
        DataTable: 'readonly',
        jQuery: 'readonly',
        M4: 'readonly',
        Sortable: 'readonly',
      },
    },
    rules: {
      ...js.configs.recommended.rules,
    },
  },
];
