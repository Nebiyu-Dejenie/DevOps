FROM ubuntu:24.04
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends kamailio tshark python3 >/dev/null && rm -rf /var/lib/apt/lists/*
COPY kamailio.cfg sip_phone.py run.sh /lab/
WORKDIR /lab
ENTRYPOINT ["bash", "/lab/run.sh"]
