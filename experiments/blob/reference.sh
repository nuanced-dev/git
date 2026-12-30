set -euo pipefail
docker exec vgblob mkdir -p /git
git -C ../.. archive dec13ab65fd1479d0d70a320aeac692fd289dcf2 | docker exec -i vgblob tar xf - -C /git
docker exec -w /git vgblob bash -ec '
make -s -j2 NO_TCLTK=YesPlease NO_GETTEXT=YesPlease NO_CURL=YesPlease NO_EXPAT=YesPlease all
./git version
sha256sum git
cd t
GIT_TEST_DEFAULT_HASH=sha1 sh t1007-hash-object.sh'
