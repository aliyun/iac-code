# ALB 监听与转发规则

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。配置 ALB 监听、默认转发与条件路由时使用本页；实例前提见[实例与可用区规划](knowledge://clouds/aliyun/products/slb/alb-network.md)，后端组见[后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-health.md)。

## 依赖顺序与复用选择

实例 → 服务器组 → 监听 → 转发规则。`ALIYUN::ALB::Listener` 依赖 `LoadBalancerId` 与后端服务器组；`ALIYUN::ALB::Rule` 依赖 `ListenerId`。

- 同栈创建：用 `Ref`/`Fn::GetAtt` 表达依赖，不硬编码资源 ID；服务器组 Ref 返回 `ServerGroupId`。
- 复用已有实例或组：其 ID 由参数接收；复用组前确认其 VPC、后端协议与监听协议匹配（见后端专题），否则转发失败。

## 监听（ALIYUN::ALB::Listener）

字段依据 [ROS ALIYUN::ALB::Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)。

- 必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort`、`DefaultActions`。`ListenerProtocol` 取 `HTTP`、`HTTPS`、`QUIC`，不支持 TCP/UDP；四层需求选 NLB/CLB。`ListenerPort` 为 1–65535 的整数。
- 默认转发：`DefaultActions` 项 `Type: ForwardGroup`，组 ID 写在 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。官方语法中该结构只含 `ServerGroupId`，不声明 `Weight`，不要把 Rule 的加权结构放进来。
- HTTPS 监听用 `Certificates` 列表项的 `CertificateId` 引用证书，可复用已有证书 ID；证书参数可用 `ALIYUN::CAS::Certificate::CertificateId` 关联已有证书。[证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)
- `Http2Enabled`（布尔）与 `SecurityPolicyId` 仅适用于 HTTPS 监听；`SecurityPolicyId` 默认 `tls_cipher_policy_1_0`。
- 超时排查：`RequestTimeout` 1–180 秒、默认 60，超时未收到后端响应返回 504；`IdleTimeout` 1–60 秒、默认 15。
- QUIC 监听关联见 `QuicConfig`，双向认证见 `CaEnabled`/`CaCertificates`，具体约束按官方定义核对。
- 健康检查配置在服务器组上，监听没有 CLB 式 `HealthCheck` 字段。Ref 返回 `ListenerId`。

## 转发规则（ALIYUN::ALB::Rule）

字段依据 [ROS ALIYUN::ALB::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

- 必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions`、`RuleActions`。
- `Priority` 1–10000，同一监听内唯一，数值越小优先级越高；新增规则先核对已占用的优先级。
- 路径匹配常见示例：`RuleConditions` 项 `Type: Path`，`PathConfig.Values` 为路径字符串列表；其他条件类型见官方定义。
- 转发动作：`RuleActions` 项 `Type: ForwardGroup`、`Order`（1–50000 的整数）、`ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。`Weight` 0–100：单组缺省 100，多组须显式提供各组权重；公开属性表未列该字段，使用前以目标环境 `GetResourceType` 回读确认。这与监听默认动作不含 `Weight` 的结构不同。
- `Direction` 常见取值 `Request`、`Response`，请求方向的路由规则用 `Request`。
- 条件项与动作项的类型字段在公开 ROS 文档和 `GetResourceType` 中都命名为 `Type`。
- Ref 返回 `RuleId`；其他输出以目标版本 attributes schema 为准。

## 易错边界

- 把 `Weight` 写进监听 `DefaultActions`，或同一监听内 `Priority` 重复，都会在部署时失败。
- HTTP→HTTPS 重定向等扩展动作的具体字段按官方 Listener/Rule 定义核对，不在本页推断。
