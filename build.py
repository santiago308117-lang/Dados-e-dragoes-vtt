
name: Build Oficial Dados e Dragoes
on: [workflow_dispatch]
jobs:
  compilar:
    runs-on: ubuntu-latest
    container:
      image: barichello/godot-ci:4.3
    steps:
      - uses: actions/checkout@v4
      - name: Preparar e Exportar APK e PC
        run: python3 build.py
        env: {SB_URL: '${{ secrets.SUPABASE_URL }}', SB_KEY: '${{ secrets.SUPABASE_ANON_KEY }}'}
      - uses: actions/upload-artifact@v4
        with: {name: dados_e_dragoes_builds, path: 'build/**/*'}


