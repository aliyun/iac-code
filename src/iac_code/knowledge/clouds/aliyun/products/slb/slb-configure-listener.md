# 配置 CLB 监听

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

本页依据 [ALIYUN::SLB::Listener schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-listener) 展开经典型 CLB 监听的协议、健康检查、会话保持与输出判断。

## 何时采用

- 在 CLB 实例上开放 `tcp`、`udp`、`http` 或 `https` 流量入口时使用 `ALIYUN::SLB::Listener`。
- 监听依赖 `Properties.LoadBalancerId`：同栈实例用 `Ref`，复用已有实例用无默认值参数。
- 后端模式在同一监听上二选一：默认服务器组配 `BackendServerPort`，虚拟服务器组配 `VServerGroupId`；不要用两种表达描述同一转发语义。

## 操作决策

- `LoadBalancerId`、`Protocol`、`ListenerPort`、`Bandwidth` 必填。`Protocol` 使用小写枚举；`ListenerPort` 为 1~65535；`Bandwidth` 为 `-1` 或 1~1000。
- `https` 必填 `ServerCertificateId`，已有服务端证书应参数化；可选 `CACertificateId`、`EnableHttp2`（字符串 `on`/`off`）与 `TLSCipherPolicy`。
- `http`/`https` 可按需配置 `Gzip`（字符串 `"true"`/`"false"`）、`IdleTimeout`（1~60）与 `RequestTimeout`（1~180）；`HttpConfig` 内部字段未覆盖时查询官方 schema，不按 API/SDK 参数名推断。
- `Scheduler` 常见取值为 `wrr`、`wlc`；`StartListener` 为 Boolean。字符串开关与 Boolean 字段不要互换写法。
- 切换协议属于结构性变更，需同步核对证书、健康检查、会话保持和四层/七层字段，不能只改 `Protocol`。

## 健康检查

`HealthCheck` 是 `Listener.Properties.HealthCheck` 下的 Map 属性，内部键不能平铺到 `Properties` 顶层。

- `Switch`（`on`/`off`）与 `HealthCheckMethod`（`head`/`get`）仅适用于 HTTP/HTTPS；`HealthCheckType` 取 `tcp` 或 `http`。
- HTTP/HTTPS 按需配置 `Domain`（`$_ip`、自定义域名或空）、`URI`（以 `/` 开头）和 `HttpCode`（如 `http_2xx`，可逗号组合）。
- `Port` 为 0~65535，`0` 表示使用后端端口；`Interval` 为 1~5；`Timeout` 为 1~50，小于 `Interval` 时会被忽略；`HealthyThreshold`、`UnhealthyThreshold` 为 1~10。
- TCP 常用 `HealthCheckType: tcp`；UDP 健康检查使用 `Req`/`Exp`（仅字母数字，最长 64）。不要把七层字段照搬到四层监听。

## 会话保持

`Persistence` 是 `Listener.Properties.Persistence` 下的 Map 属性。

- HTTP/HTTPS：`StickySession` 取 `on`/`off`；`StickySessionType="insert"` 时配置 `CookieTimeout`（1~86400），`StickySessionType="server"` 时配置 `Cookie`（1~200 字符，不能以 `$` 开头，只含字母数字，不含逗号、分号或空格）。
- HTTP/HTTPS 可按需开启 `XForwardedFor` 系列转发头：`XForwardedFor`、`XForwardedFor_proto`、`XForwardedFor_SLBID`、`XForwardedFor_SLBIP`、`XForwardedFor_ClientSrcPort`、`XForwardedFor_SLBPORT`。
- TCP/UDP 使用 `PersistenceTimeout`（0~1000）。

## 输出边界

合法 `Fn::GetAtt` 属性为 `LoadBalancerId`、`ListenerPortsAndProtocol`、`Arn`；CLB 监听没有 `ListenerId` 返回属性，不要虚构输出。
