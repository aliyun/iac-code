# ALB 监听与内容路由

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 只按端口收流量、后端固定：一个 `ALIYUN::ALB::Listener` 加默认转发动作即可。
- 按路径、域名等条件分流，或需要加权灰度：在监听下追加 `ALIYUN::ALB::Rule`。
- 复用已有监听：规则通过参数接收 `ListenerId`，不重复创建监听。

## 监听的依赖与选择

- 官方属性表中必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort`、`DefaultActions`。
- `ListenerProtocol` 取 `HTTP`、`HTTPS`、`QUIC`，不支持 TCP/UDP；四层需求改用 NLB 或 CLB。`ListenerPort` 为 1~65535 的整数。
- HTTPS/QUIC 监听均需服务器证书，HTTPS 还需选择 TLS 安全策略（[创建和管理ALB监听](https://help.aliyun.com/zh/slb/application-load-balancer/create-and-manage-listeners)）。ROS 中 HTTPS 监听通过 `Certificates[].CertificateId` 引用证书；复用已有证书时经参数传入证书管理服务（CAS）的证书 ID，可用 `ALIYUN::CAS::Certificate::CertificateId` 关联。`Http2Enabled`（布尔）只在 HTTPS 场景有意义，承载 gRPC 后端时须开启。QUIC 监听用 `QuicConfig`，`SecurityPolicyId`、`CaEnabled` 等按安全要求选配。
- 默认转发写 `DefaultActions[].Type: ForwardGroup`，组 ID 放在 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。官方结构里该处的组项只有 `ServerGroupId`，没有 `Weight`：单组转发不需要权重，多组加权分流放到规则动作里，不要把规则的加权结构搬进默认动作。
- `Ref` 返回监听 ID，`Fn::GetAtt` 可取 `ListenerId`。实例域名 `DNSName` 属于实例资源，不在监听上。

## 转发规则的依赖与选择

- 官方属性表中必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions`、`RuleActions`。`RuleName` 长度 2~128 个字符，以英文字母或汉字开头。
- `Priority` 为 1~10000 的整数，同一监听内必须唯一，取值越小优先级越高。
- 条件项与动作项的类型字段都叫 `Type`（公开文档与 `GetResourceType` 一致）。路径匹配用 `RuleConditions[].Type: Path` 配 `PathConfig.Values`（如 `/api/*`）；其他条件类型见官方资源定义。
- 动作执行顺序用 `RuleActions[].Order`，1~50000 的整数，同一规则内不能重复，按从小到大执行。
- 加权转发用 `RuleActions[].Type: ForwardGroup` 配 `ForwardGroupConfig.ServerGroupTuples`，组项含 `ServerGroupId` 与整数 `Weight`（0~100）。单目标可省略权重（默认 100），多目标必须逐项显式给出权重，否则分流行为不确定。
- `Direction` 取 `Request` 或 `Response`，请求方向的内容路由用 `Request`。
- 重定向、重写、固定响应等动作类型及其配置结构见官方规则资源页，不要凭记忆拼字段。
- `Fn::GetAtt` 可取 `RuleId`、`ListenerId`；不要声称 `RuleIds` 在所有版本可用。

## 依赖顺序与易错边界

- 依赖链：实例 → 监听 → 规则；服务器组独立创建，被默认动作或规则动作引用。同栈用 `Ref` / `Fn::GetAtt` 串起来，跨栈用参数。
- 健康检查配在服务器组，不在监听；监听上没有 CLB 风格的 `HealthCheck` 顶层字段。
- 后端协议与前端协议不匹配（例如 gRPC 后端接 HTTP 前端）会导致转发异常，先核对 [后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-backend-health.md)。
- 同一监听内重复 `Priority`、同一规则内重复 `Order`，都是常见的校验失败原因。

## 来源

- [ALIYUN::ALB::Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- [ALIYUN::ALB::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
- [证书资源与参数关联](https://help.aliyun.com/zh/ros/cas-resources)
- [创建和管理ALB监听](https://help.aliyun.com/zh/slb/application-load-balancer/create-and-manage-listeners)
