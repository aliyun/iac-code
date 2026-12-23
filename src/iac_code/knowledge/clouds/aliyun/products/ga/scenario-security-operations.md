# 场景接入与安全高可用

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。实例与路由选型见[场景复核](knowledge://clouds/aliyun/products/ga/instance-routing.md)，源站绑定和健康检查见[终端节点专题](knowledge://clouds/aliyun/products/ga/endpoint-operations.md)。地域、线路与资格按[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)核对。

本页整理 GA 接入场景、安全与高可用的可复用判断；具体资源字段以当前 Schema 与官方资源页为准。

## 公网域名与第三方接入

- DSW、模型或镜像下载、Model Studio API 等用真实公网域名，固定调用方仅放行其 NAT/出口 IP。
- Web 接 WAF 前确认地域、付费和资格。
- SSL-VPN 协议、端口须与 VPN 一致，GA 不替代 VPN 加密。

## 客户端真实 IP 保留

- HTTP/HTTPS 用 `X-Forwarded-For` 取真实客户端 IP，后端正确解析代理链。
- TCP 仅后端支持时启用 Proxy Protocol 或 Schema 返回的源 IP 保留。
- IPv6 访问 IPv4 源站时 UDP 不保证保留 IPv6 源 IP。

## 访问控制与合规

- 监听只开放业务端口，固定客户端使用 ACL 白名单前核对策略组条目、现有关联与空组行为，见[监听访问控制专题](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。
- HTTPS 证书作为外部输入，扩展证书关联见[HTTPS 监听扩展证书专题](knowledge://clouds/aliyun/products/ga/https-listener-certificate-operations.md)。
- 中国内地 Web 服务检查 ICP 备案，跨境线路按资质与可用性选择。

## 健康检查与容灾

- 健康检查、权重和流量比例仅用于标准型智能路由；生产默认开启，HTTP(S) 用专用健康路径，TCP 用 TCP 探测。
- 基础型、自定义路由不套用，独立设计探测容灾。
