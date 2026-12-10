# 配置 ALB 监听与路由规则

[返回主参考](knowledge://clouds/aliyun/products/slb/slb.md)

监听定义 ALB 的前端协议、端口与默认转发；同一监听需要按路径、域名等条件分流，或需要重写、重定向等动作时，才追加规则。先有实例和服务器组，再创建监听，最后按业务路由添加规则。

## 何时创建监听

- `ALIYUN::ALB::Listener` 在 `LoadBalancerId` 指向的实例上开放 HTTP、HTTPS 或 QUIC 入口，并配置 `DefaultActions` 默认转发。同栈实例可用 `Ref` 或 `Fn::GetAtt` 引用；复用已有实例时由参数传入 ID。
- 必填依赖包括 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort` 和 `DefaultActions`；端口为 1~65535，协议需与后端服务器组协议匹配。
- 简单转发在 `DefaultActions` 中使用 `Type: ForwardGroup`，目标组 ID 写在 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。监听默认动作不声明 `Weight`，不要把规则动作的加权结构复制到这里。[Listener 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- HTTPS 监听需要 `Certificates[].CertificateId`。复用已有证书时，参数可配合 `ALIYUN::CAS::Certificate::CertificateId` 关联属性选择；证书归属和有效期需在部署前核对。[证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)
- `Http2Enabled` 仅适用于 HTTPS 监听；HTTP 或 QUIC 场景不要机械套用。

## 何时创建规则

- `ALIYUN::ALB::Rule` 仅在需要按路径、域名、Header、Cookie 等条件把流量分发到不同服务器组时使用；所有流量都去默认组时不创建规则。
- 规则通过 `ListenerId` 关联监听，必填 `RuleName`、`Priority`、`RuleConditions` 和 `RuleActions`。`RuleName` 长度为 2~128 个字符；`Priority` 为 1~10000，同一监听内唯一，数值越小优先级越高。
- 条件项用 `RuleConditions[].Type`，常见示例包括 `Path`、`Host`、`Method`、`Cookie`、`Header`、`QueryString`，并填写对应配置，例如 `Path` 条件用 `PathConfig.Values`；动作项用 `RuleActions[].Type`。
- 转发动作使用 `Type: ForwardGroup`，`Order` 为 1~50000；多目标组时可按需配置 `Weight`，取值 0~100，单组常见缺省为 100。`Direction` 区分 `Request` 请求路由与 `Response` 响应处理。[Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)

## 引用与易错边界

- `Ref` 分别返回 `ListenerId` 或 `RuleId`；同栈引用监听时用监听资源输出，复用已有规则时由参数传入 ID。
- 条件路由规则与默认转发不是同一结构：规则可带 `Order` 和目标组权重，默认监听动作不带权重。公开 ROS 文档与 `GetResourceType` 都以 `Type` 命名条件项和动作项的类型字段，不要使用其他别名。
- 证书、监听协议和后端协议需同时匹配；否则可能在模板校验或运行期转发阶段失败。
