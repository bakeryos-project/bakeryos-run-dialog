py.install_sources(
  [
    'bakeryos_rundialog/__init__.py',
    'bakeryos_rundialog/__main__.py',
    'bakeryos_rundialog/history.py',
    'bakeryos_rundialog/main.py',
    'bakeryos_rundialog/runner.py',
    'bakeryos_rundialog/window.py',
  ],
  subdir: 'bakeryos_rundialog',
  preserve_path: false,
)

launcher_conf = configuration_data()
launcher_conf.set('PYTHON', py.full_path())
launcher_conf.set('MODULEDIR', py.get_install_dir())

configure_file(
  input: 'bakeryos-run-dialog.in',
  output: 'bakeryos-run-dialog',
  configuration: launcher_conf,
  install: true,
  install_dir: get_option('bindir'),
  install_mode: 'rwxr-xr-x',
)
