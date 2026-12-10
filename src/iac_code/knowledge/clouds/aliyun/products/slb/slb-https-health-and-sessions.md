# SLB 证书、健康检查与会话保持

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

本页只整理三类负载均衡共用的证书、HTTPS 入口、健康检查路径与响应、会话保持判断；产品专属字段和取值域分别见 [CLB 实例、监听与后端挂载](knowledge://clouds/aliyun/products/slb/slb-clb-instance-and-listeners.md)、[ALB 后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-health-check.md)、[ALB 监听与转发路由](knowledge://clouds/aliyun/products/slb/alb-listener-and-routing.md) 和 [配置 NLB 监听、后端与健康检查](knowledge://clouds/aliyun/products/slb/nlb-listener-and-backend.md)。

## 证书与 HTTPS 终止

- 证书先上传或购买到阿里云数字证书管理服务（SSL Certificates Service），模板只引用证书 ID，不在模板中保存私钥或证书内容。
- 复用证书时通过参数接收证书 ID；常用关联属性为 `ALIYUN::CAS::Certificate::CertificateId`（[证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)）。
- 引用位置：CLB HTTPS 监听、ALB HTTPS 监听、NLB `TCPSSL` 监听分别在各自监听资源配置证书。ALB 用 `Certificates[].CertificateId`；NLB 用 `CertificateIds` 提供服务器证书；CLB 的具体字段名以 listener schema 为准，不要照搬 ALB/NLB 字段。

## HTTP 到 HTTPS 的入口策略

需要统一强制 HTTPS 入口时，优先评估 ALB 监听的重定向能力，并把 HTTP 监听与 HTTPS 监听作为同一入口策略整体规划。CLB 的监听重定向配置入口与适用协议以官方监听文档核对，不在证据不全时推断字段；NLB 是四层产品，TLS 由 `TCPSSL` 监听终止，不做 HTTP 层跳转，需要应用层跳转时选 ALB。相关字段见 [ALB 监听与转发路由](knowledge://clouds/aliyun/products/slb/alb-listener-and-routing.md)。

## 健康检查路径与响应

- 优先使用专用健康检查端点（常见示例 `/health`），以 2xx 响应视为健康；避免用业务复杂接口做健康检查，防止业务慢请求被误判为后端故障。
- 路径、响应码和阈值是产品专属字段：CLB 用 `HealthCheck.URI`（1–80 字符、以 `/` 开头）与 `HttpCode`；ALB 用 `HealthCheckPath` 与 `HealthCheckCodes`（如 `http_2xx`）；NLB 用 `HealthCheckUrl` 与 `HealthCheckHttpCode`。这些值只影响健康判定，不是业务返回值。
- 检查方法仅在 HTTP 类检查中生效，常见 `GET`/`HEAD`；CLB `Timeout` 小于 `Interval` 时超时无效。跨产品迁移时逐项显式确认，不要照搬默认值。
- “健康阈值 3 次、不健康阈值 3 次、间隔 5 秒”是常见起步值，不是 schema 校验规则；部署前按产品文档、后端启动时间和故障恢复目标调整。
- 健康检查只判定后端可用性，不能替代应用日志、指标或业务拨测。

## 会话保持

- CLB 支持基于 Cookie 的会话保持；ALB 支持基于 Cookie 和源 IP 的会话保持；NLB 通过服务器组的布尔属性 `PersistenceEnabled` 控制。
- 有登录态、长连接或 sticky routing 要求时开启；无状态应用不开启，便于水平扩展和故障转移。
- 会话保持会改变故障时的后端切换行为；开启后要同时验证健康检查阈值和后端容量，避免请求集中在少数节点。NLB 保留客户端源 IP 与 `TCPSSL` 卸载、Proxy Protocol 互相牵制，判断链路见 [配置 NLB 监听、后端与健康检查](knowledge://clouds/aliyun/products/slb/nlb-listener-and-backend.md)。

## 易错边界

- 证书 ID、监听协议和后端协议必须一致规划：在负载均衡侧终止 TLS 时，后端协议按所选产品明确选择；是否回源加密由产品能力和后端配置共同决定。
- 健康检查路径应部署在真实后端进程上，不要只检查网关或静态占位服务。
- 会话保持、源 IP 保留和调度算法互相影响；具体字段位置与完整约束见对应产品专题。

来源：[CLB Listener schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-listener) · [ALB ServerGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup) · [NLB ServerGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup)。
