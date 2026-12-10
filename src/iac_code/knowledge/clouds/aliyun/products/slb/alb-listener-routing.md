# 配置 ALB 监听与转发路由

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。本专题整理 `ALIYUN::ALB::Listener` 与 `ALIYUN::ALB::Rule` 的依赖、协议与证书条件，以及默认转发与条件转发的结构差异。

## 何时创建

- 需要暴露 HTTP、HTTPS 或 QUIC 应用层流量并转发到后端时创建监听；需要 TCP/UDP 四层转发时改选 NLB。完整必填字段见[官方监听定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)。
- 所有流量无条件转发到同一目标组时使用监听 `DefaultActions`；需要按路径、域名等条件分流时，再在同一监听下创建 `ALIYUN::ALB::Rule`。默认转发处理未命中规则的请求，规则命中后按 `RuleActions` 执行，两种结构不能混用。
- 已有监听满足协议、端口、证书和转发要求时复用该监听供规则引用，不重复创建语义相同的监听。

## 依赖与协议条件

- 监听通过 `LoadBalancerId` 挂载到实例；同栈创建时用 `Ref` 或 `Fn::GetAtt` 引用实例，复用已有实例时通过参数传入 ID。`ListenerProtocol` 支持 `HTTP`、`HTTPS`、`QUIC`，不是 TCP/UDP；`ListenerPort` 为 1–65535 的整数。
- HTTPS 监听必须配置 `Certificates` 列表，列表项用 `CertificateId` 引用实际证书；复用已有证书可用 `ALIYUN::CAS::Certificate::CertificateId` 关联属性选择（[ROS 证书资源](https://help.aliyun.com/zh/ros/cas-resources)），不把证书 ID 写成常量。
- `Http2Enabled` 仅适用于 HTTPS 监听。健康检查字段在服务器组，不要给监听添加 CLB 风格的 `HealthCheck` 配置。
- 规则通过 `ListenerId` 挂载到监听；同栈创建时引用本模板监听，复用已有监听时通过参数传入 ID。完整必填字段见[官方规则定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

## 默认转发与条件转发

- 监听默认转发写在 `DefaultActions`：列表项 `Type: ForwardGroup`，后端组 ID 位于 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。该结构不声明 `Weight`，不要把规则加权字段复制到默认转发。
- 路径条件用 `RuleConditions[].Type: Path` 和 `PathConfig.Values`；转发动作用 `RuleActions[].Type: ForwardGroup`、`Order`（1–50000 的整数）和 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。条件项与动作项的类型字段均命名为 `Type`。
- 规则转发元组中，多个目标组应为每项显式填写 0–100 的整数 `Weight`；该加权结构仅适用于 `RuleActions`，缺省行为以目标 schema 为准。
- `Priority` 为 1–10000 的整数，同一监听内唯一，数值越小优先级越高。`Direction` 支持 `Request` 或 `Response`，与 `RuleActions` 同层；请求路由使用 `Request`。
- 监听的 `Ref` 返回 `ListenerId`；规则的 `Ref` 返回 `RuleId`，其他输出以目标版本 attributes schema 为准。

## 复用还是同栈创建

- 复用已有监听时，只创建规则并传入 `ListenerId`；复用已有服务器组时，在转发元组中传入 `ServerGroupId` 并核对 VPC、协议与健康检查。
- 同栈创建时，用 `Ref` 或 `Fn::GetAtt` 表达 LoadBalancer → Listener → Rule 依赖，转发引用同栈 `ServerGroupId`。
- VPC、交换机、证书等外部 ID 参数化或引用既有资源，不写固定云资源 ID。

## 易错边界

- 把规则的 `Weight` 或 `Order` 复制到监听 `DefaultActions`，或把 `Direction` 写进 `RuleActions` 列表项。
- HTTPS 监听漏配 `Certificates`，HTTP 监听误配 `Http2Enabled`，前端协议、后端协议与证书条件不匹配。
- `Priority` 在同一监听内重复，或把范围写成 0–10000。
- 把“同一规则内目标组不重复”当作 ALB 通用 API 约束；它只在业务策略明确要求时作为校验条件。

## 官方参考

- [ALIYUN::ALB::Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- [ALIYUN::ALB::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
