# 发布终端节点服务（提供方）

返回主入口：[私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

## 何时采用

把自己 VPC 内已有负载均衡实例背后的服务开放给其他 VPC 或账号私网访问时，新建 `ALIYUN::PrivateLink::VpcEndpointService`，同栈挂载后端。服务资源实例通常复用已有对象，用参数传入实例 ID 与可用区，避免为接入额外新建网络；账号授权与连接审批属提供方责任。终端节点服务已存在（含跨栈复用）、只需增删后端时，改用 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`，见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。使用方侧配置见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。

## 依赖什么

- 已有支持 PrivateLink 的服务资源实例：官方同地域共享流程支持公网/私网 NLB、ALB 实例与按量付费的私网 CLB 实例（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）；ROS 中文资源页当前要求 CLB 为专有网络类型且具备 PrivateLink 功能（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)）。
- 服务资源所属可用区决定使用方可选的终端节点可用区（交集约束见主入口）。
- 跨账号使用方的阿里云账号 ID，用于白名单授权。

## 服务资源绑定：Resource 列表

- `Properties.Resource` 是对象列表，每项含 `ZoneId`（服务资源所属可用区）、`ResourceId`（已有实例 ID）、`ResourceType`，可在多个可用区发布；列表项子字段均不允许更新。
- 数量上限：官方资源页说明一个服务最多支持添加 20 个服务资源；官方 Schema 摘录另注明单次请求最多添加 10 个，其列表长度约束（Max 500）与页面描述不一致，实际配额以目标版本官方定义为准，不据快照推断（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)）。
- `Resource[].ResourceType` 与 `ServiceResourceType` 的常见示例为小写 `slb`（CLB）、`alb`（ALB）：中文资源页当前仅列 `slb`，Schema 摘录含 `alb` 但不完整，完整枚举以官方资源定义为准，不与 OpenAPI 取值混用。`ServiceResourceType` 不允许更新。官方 CLB 接入写法见[模板示例](https://github.com/aliyun/ros-templates/blob/master/resources/privatelink/vpc-endpoint.yml)。

最短局部片段（占位符仅示意嵌套，不是固定取值）：

```yaml
Properties:
  Resource:
    - ZoneId: <服务资源可用区参数或引用>
      ResourceId: <已有服务资源实例参数或引用>
      ResourceType: slb
```

## 访问控制：白名单与连接审批

- `Properties.User` 是账号 ID 白名单列表（注意属性名为单数 `User`），最多 20 个账号，可更新，只写入需要授权的账号。服务创建后系统默认把提供方账号加入白名单；跨账号用户须先被加入白名单才能发起连接请求（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。
- `Properties.AutoAcceptEnabled`（布尔，可更新）：`true` 自动接受终端节点连接请求；`false` 时提供方须对每个连接请求人工允许/拒绝。创建后修改该选项不影响已连接的终端节点（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。默认值的官方摘录不完整，不作断言。
- 组合策略（[官方建议](https://help.aliyun.com/zh/privatelink/share-your-service/)）：受信任的少数账号加白名单并开启自动接受；面向更广泛用户时白名单配置 `*` 开放并关闭自动接受、逐一审批。`*` 属产品侧白名单配置，ROS `User` 列表的取值形态以官方 Schema 为准。

## 带宽与付费方

- `Properties.ConnectBandwidth`：终端节点连接的默认最大带宽，整数，取值 100–1024，单位 Mbit/s，超出范围无效；可更新（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)）。
- `Properties.Payer`：枚举 `Endpoint`（服务使用方承担）或 `EndpointService`（提供方承担）；产品默认付费方为服务使用方，确定后不支持修改，ROS 侧该属性不允许更新，创建前按商务约定确定（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)、[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)）。

## 解析、删除与高可用

- `Properties.ZoneAffinityEnabled`：是否把域名解析到就近可用区的 IP，默认 `false`，可更新。
- `Properties.DeletionForce`：服务仍有终端节点连接时是否强制删除，默认 `false`；置 `true` 会影响已接入的消费方，删除在用服务前先评估存量连接的处置方式。
- 提供方高可用组合（[官方建议](https://help.aliyun.com/zh/privatelink/share-your-service/)）：服务资源为 NLB、ALB 时添加多可用区实例；为 CLB 时添加多个主可用区不同的实例。使用方侧的多可用区与域名访问见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)。
- 付费方、就近解析、强制删除等可选能力只在业务需要时显式写入，不主动补齐可选默认值。

## 返回值与命名

- `Fn::GetAtt` 可读 `ServiceId`、`ServiceName`、`ServiceDomain`（使用方接入引用的依据）；官方 Schema 快照另含 `Arn`、`MaxBandwidth`、`MinBandwidth`、`ServiceDescription`。同栈使用方直接引用这些返回值；跨栈经 `Outputs` 输出再由对方参数承接。属性集合随版本变化，未确认时查目标官方 Schema。
- `Properties.ServiceDescription` 长 2–256 字符，以英文字母或汉字开头，可包含英文字母、汉字、数字、下划线（_）和短划线（-）。

## 易错边界

- `Resource` 是对象列表、白名单是 `Properties.User` 列表；不要展平为字符串，也不要凭 OpenAPI（如 `CreateVpcEndpointService`）参数另造顶层后端绑定/白名单字段。
- `ResourceType` 用小写（`slb`，不是 `CLB`/`Slb`）；`Payer` 只接受 `Endpoint`、`EndpointService`。
- `Properties.Tags` 为对象列表（`Key`/`Value`），最多 20 个；不把凭据写入模板或标签。
- 服务资源可用区与消费侧可用区交集属部署前提，模板静态校验不能证明连通性。
