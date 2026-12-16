install_data(
  'org.bakeryos.rundialog.desktop',
  install_dir: get_option('datadir') / 'applications',
)

desktop_utils = find_program('desktop-file-validate', required: false)
if desktop_utils.found()
  test(
    'Validate desktop file',
    desktop_utils,
    args: [meson.current_source_dir() / 'org.bakeryos.rundialog.desktop'],
  )
endif

install_data(
  'org.bakeryos.rundialog.metainfo.xml',
  install_dir: get_option('datadir') / 'metainfo',
)

appstreamcli = find_program('appstreamcli', required: false, disabler: true)
test(
  'Validate appstream file',
  appstreamcli,
  args: [
    'validate', '--no-net', '--explain',
    meson.current_source_dir() / 'org.bakeryos.rundialog.metainfo.xml',
  ],
)

subdir('icons')
