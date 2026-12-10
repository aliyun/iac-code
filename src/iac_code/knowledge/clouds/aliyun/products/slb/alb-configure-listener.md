# 配置 ALB 监听与转发规则

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

## 何时采用

- 需要定义前端协议、端口、证书和默认转发目标时，声明 `ALIYUN::ALB::Listener`。
- 需要在同一监听内按路径等条件区分转发目标时，在监听之后声明 `ALIYUN::ALB::Rule`。仅所有流量进入同一后端时不需要规则。
- 复用已有监听时，不重复创建 Listener；规则通过参数传入的监听 ID 关联。同栈创建时，规则引用同栈监听 ID。

## 监听

- `ALIYUN::ALB::Listener` 必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort` 和 `DefaultActions`。依据：[ROS Listener schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)。
- `ListenerProtocol` 支持 `HTTP`、`HTTPS`、`QUIC`；ALB 不是 TCP/UDP 四层监听，不要把 `Protocol` 或 CLB 监听结构复制到 ALB。
- `ListenerPort` 为 `1..65535` 的整数。
- 同栈实例用 `Ref` 或 `Fn::GetAtt: LoadBalancerId` 引用；已有实例 ID 通过参数传入。
- HTTPS 监听需要 `Certificates[].CertificateId`。证书 ID 应参数化，可用 `ALIYUN::CAS::Certificate::CertificateId` 关联已有证书，见 [ROS 证书资源](https://help.aliyun.com/zh/ros/cas-resources)；证书存在性和权限需部署前核验。
- `Http2Enabled` 仅适用于 HTTPS 相关场景，不要用于 HTTP 监听。
- 默认转发路径为 `DefaultActions[].Type: ForwardGroup` 与 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。当前 ROS 默认动作结构不声明 `Weight`，不要把 Rule 的加权转发结构复制到 `DefaultActions`。
- 服务器组 ID 可来自同栈 `Ref` / `Fn::GetAtt: ServerGroupId`，也可来自参数传入的已有组 ID。

## 转发规则

`ALIYUN::ALB::Rule` 通过 `ListenerId` 关联监听。必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions` 和 `RuleActions`。依据：[ROS Rule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

- `Priority` 范围为 `1..10000`，同一监听内唯一；数值越小优先级越高。
- `Direction` 位于资源 `Properties` 下，取值 `Request` 或 `Response`，与 `RuleActions` 同层，不属于动作列表项。请求路由使用 `Request`。
- 常见路径条件写在 `RuleConditions[].Type: Path` 和 `RuleConditions[].PathConfig.Values`。路径只是常见示例，其他条件类型和完整校验以官方 schema 为准。
- 转发动作使用 `RuleActions[].Type: ForwardGroup`、`RuleActions[].Order` 和 `RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。
- `Order` 范围为 `1..50000`；多服务器组转发时，每个组项的 `Weight` 范围为 `0..100` 并应显式区分流量比例。转发到单个服务器组时 `Weight` 可缺省，缺省值为 `100`。
- 条件项与动作项的类型字段均为 `Type`，不要改写为其他字段名。
- 同栈监听和服务器组用引用表达式建立依赖；已有监听或服务器组用参数传入 ID。不要用名称相似或固定字符串伪造资源 ID。

## 引用与输出

- `Listener` 的 `Ref` 返回监听 ID，`Fn::GetAtt` 可用已核对的 `ListenerId`。
- `Rule` 的 `Ref` 返回规则 ID，`Fn::GetAtt` 可用已核对的 `RuleId`。
- 其他输出属性或版本差异，以目标 ROS attributes schema 为准。

## 易错边界

- Listener 默认转发与 Rule 转发的字段结构不同，不要互相套用。
- HTTPS 证书、已有监听 ID、已有服务器组 ID 均应通过参数或引用表达；模板生成不证明证书可访问或流量已验证。
