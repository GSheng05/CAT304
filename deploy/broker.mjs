// Ephemeral local demo broker. No retained publications or persistent sessions.
import { Aedes } from 'aedes'
import { createServer } from 'node:tls'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
const read = file => readFileSync(join(process.env.CG_TLS, file))
const topics = {edge: ['candidate','heartbeat','evidence'], server: ['request','done']}
const allows = (role, topic) => topics[role].some(k => 'cg/v1/room1/' + k === topic)
const broker = await Aedes.createBroker({
  authenticate(client, user, password, cb) {
    client.role = client.conn.getPeerCertificate().subject.CN
    cb(null, client.clean && ['server','edge'].includes(client.role) && client.id === 'cg-'+client.role)
  },
  authorizePublish(client, packet, cb) {
    const ok = client && !packet.retain && packet.payload.length <= 1924096 && allows(client.role, packet.topic)
    cb(ok ? null : new Error('publication denied'))
  },
  authorizeSubscribe(client, sub, cb) {
    cb(null, allows(client.role === 'edge' ? 'server' : 'edge', sub.topic) ? sub : null)
  }
})
const listener = createServer({
  ca: read('ca.crt'), cert: read('broker.crt'), key: read('broker.key'),
  requestCert: true, rejectUnauthorized: true, minVersion: 'TLSv1.2'
}, broker.handle)
listener.listen(Number(process.env.CG_PORT ?? 8883), '127.0.0.1', () => console.log('broker ready'))
