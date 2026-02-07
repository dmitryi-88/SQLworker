import logging

log = logging.getLogger('logger')
log.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%H:%M:%S:')
handler = logging.FileHandler('logs.log', encoding='utf-8')
handler.setFormatter(formatter)
handler.setLevel(logging.INFO)
log.addHandler(handler)
