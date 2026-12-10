# 配置 ALB 监听与转发规则

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

本专题覆盖 `ALIYUN::ALB::Listener` 与 `ALIYUN::ALB::Rule`；实例、服务器组与成员绑定见 [创建 ALB 实例与后端服务器组](knowledge://clouds/aliyun/products/slb/alb-instance-servergroup.md)，健康检查见 [配置 ALB 健康检查](knowledge://clouds/aliyun/products/slb/alb-health-check.md)。

## 何时采用

- 固定端口的全量流量只配置监听 `DefaultActions`；需要按路径、HTTP 标头、Cookie、请求方法等条件分流，或多个业务共享一个监听时，在监听下创建 `Rule`。未命中任何规则的流量走监听默认动作。
- 前端协议为 `HTTP`、`HTTPS` 或 `QUIC`；TCP/UDP 入口应选择 NLB/CLB，不要把 ALB 当作纯四层入口。[什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)

## 监听依赖

- `ALIYUN::ALB::Listener` 必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort` 与 `DefaultActions`。`ListenerPort` 为 1–65535 的整数；`Http2Enabled` 仅 HTTPS 监听支持。[Listener 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- 默认转发写 `DefaultActions[].Type: ForwardGroup`，后端组 ID 位于 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。同栈服务器组用 `Fn::GetAtt` 取 `ServerGroupId`，复用已有组时由参数传入 ID。
- HTTPS 监听用 `Certificates[].CertificateId` 引用服务器证书，TLS 在前端监听终结，不在服务器组或规则内终结。证书 ID 可用 `ALIYUN::CAS::Certificate::CertificateId` 参数关联选择已有证书。[证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)
- 监听输出 `ListenerId`；同栈规则通过 `Ref` 或 `Fn::GetAtt` 关联监听，复用已有监听时传入其 ID。

## 规则与优先级

- `ALIYUN::ALB::Rule` 必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions` 与 `RuleActions`。`Priority` 为 1–10000 的整数，同一监听内唯一，数值越小优先级越高；`RuleActions[].Order` 为 1–50000 的整数且不重复。[Rule 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
- 路径条件用 `RuleConditions[].Type: Path` 与 `RuleConditions[].PathConfig.Values`；官方产品说明还支持基于 HTTP 标头、Cookie、请求方法等条件，未核对的条件结构以目标版本资源定义为准。
- 转发动作用 `RuleActions[].Type: ForwardGroup`，后端组 ID 位于 `RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。`Direction` 与 `RuleActions` 同层，请求方向路由使用 `Request`；响应方向等高级取值以官方定义为准。
- 规则输出 `RuleId`。跨监听复用规则配置时，以规则业务语义为准重建或参数化，不假设 `RuleId` 可跨监听迁移。

## 易错边界

- 监听默认动作与规则动作的后端组 ID 字段同名但父级不同：前者在 `Listener.DefaultActions`，后者在 `Rule.RuleActions`。复制字段时必须同时调整父级。
- 公开 ROS `Listener` 与 `Rule` 定义中的 `ServerGroupTuples` 列表项均只列出 `ServerGroupId`；不要把 API、旧稿或相邻资源中的 `Weight` 直接抄入。若确实需要按权重分流，先核对目标版本 Rule schema 或官方 API 完整定义。
- 健康检查不在监听上，ALB 没有 CLB 式 Listener `HealthCheck` 字段；检查策略见 [配置 ALB 健康检查](knowledge://clouds/aliyun/products/slb/alb-health-check.md)。
- 规则优先级和动作顺序解决命中与执行顺序，不能替代服务器组健康检查、调度或慢启动能力。
