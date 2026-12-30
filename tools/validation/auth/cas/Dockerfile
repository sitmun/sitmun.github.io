# The published CAS image plus the modules build.gradle collected. A library the image already has is left as it is.
FROM apereo/cas:7.3.0@sha256:7ef9a826c85c121e18ddbb2ac820db3807647a843b65f9cf7948fbd3f1809547
COPY build/modules /tmp/modules
# cas.war starts with a shell script, which jar -u cannot keep, so it is packed again. Spring Boot reads only stored libraries.
RUN mkdir /tmp/war && cd /tmp/war && jar xf /docker/cas/war/cas.war \
 && cp -n /tmp/modules/*.jar WEB-INF/lib/ \
 && jar -c -0 -f /docker/cas/war/cas.war -m META-INF/MANIFEST.MF . && rm -rf /tmp/war /tmp/modules
