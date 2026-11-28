#!/bin/sh
set -eu
pkg_dir=$1
compat=/opt/baidunetdisk-gtk-compat
system=/usr/lib/x86_64-linux-gnu/gdk-pixbuf-2.0
versioned=/2.10.0/loaders
lib="$pkg_dir/usr/lib/x86_64-linux-gnu"
private="$lib/gdk-pixbuf-2.0"
install -d -m 0755 "$compat/loaders"
cp -a "$lib"/libgdk_pixbuf-2.0.so.0* "$compat/"
install -m 0644 "$private$versioned/"*.so "$compat/loaders/"
install -m 0644 "$system$versioned/libpixbufloader_svg.so" "$compat/loaders/"
install -m 0644 "$pkg_dir/usr/share/doc/libgdk-pixbuf-2.0-0/copyright" "$compat/copyright"
LD_LIBRARY_PATH=$compat "$private/gdk-pixbuf-query-loaders" "$compat"/loaders/*.so > "$compat/loaders.cache"
grep -Fq "$compat/loaders/libpixbufloader_svg.so" "$compat/loaders.cache"
