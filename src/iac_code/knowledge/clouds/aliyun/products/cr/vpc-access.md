# 开通 VPC 内网访问

返回[容器镜像服务 ACR 企业版主入口](knowledge://clouds/aliyun/products/cr/cr.md)。

## 何时采用

- 已有企业实例需要在指定 VPC 内访问镜像或 Chart 模块，且已有同地域 VPC 与该 VPC 内的交换机时，使用 `ALIYUN::CR::InstanceVpcEndpointLinkedVpc` 绑定它们（[schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancevpcendpointlinkedvpc)）。
- 该资源只做实例级网络绑定，不创建企业实例、VPC、交换机、命名空间或仓库；要求复用网络时不要重复创建这些资源。
- `Registry` 与 `Chart` 分别绑定：按用户访问的模块选择 `ModuleName`，不要为一个模块的需求自动补另一个模块。
- 仅需要公网访问或不需要 VPC 内网分发时，不应为了“网络能力”而添加该绑定；公网访问、跨地域访问与权限授予不由此资源决定。

## 依赖与配置

- `Properties.InstanceId`：企业实例 ID。已有实例用 `Ref` 引用输入参数；同栈新建实例用 `Fn::GetAtt` 取实例的 `InstanceId`。
- `Properties.VpcId`：已有 VPC ID，须与企业实例同地域。
- `Properties.VswitchId`：上述 VPC 内的已有交换机 ID；资源属性键精确拼写为 `VswitchId`，其中 `switch` 的 `s` 为小写。
- `Properties.ModuleName`：绑定模块，常见取值 `Registry`（镜像仓库）或 `Chart`（Chart 仓库）；完整定义以官方 schema 为准。
- `Properties.EnableCreateDNSRecordInPvzt`：布尔，控制是否为该 VPC 自动写入 PrivateZone 解析记录。用户明确要求自动创建解析时设 `true`；用户自管解析并要求关闭自动创建时显式设 `false`。该开关只控制解析记录，不决定网络连通本身。
- 绑定不改变仓库可见性和 RAM 授权；内网拉取仍需要相应访问控制、路由与客户端网络配置。

## 可引用输出

`InstanceId`、`VpcId`、`VswitchId`（后两者与属性同名同拼写）；完整返回清单以官方 schema 为准。

## 易错边界

- 网络与实例必须同地域，交换机必须属于指定 VPC；跨地域或跨 VPC 引用不能靠该资源修正。
- 资源属性键是 `VswitchId`，不要写成 `VSwitchId`。参数选择器 `ALIYUN::ECS::VSwitch::VSwitchId` 中的大写 `S` 属于另一个上下文，不能互相改写。
- DNS 属性名固定为 `EnableCreateDNSRecordInPvzt`（对应 PrivateZone）；不要凭 API 动作名或记忆改写成 `EnableCreateDNSRecordInACR`、`EnableCreateDNS` 等变体。
- 私有仓库不等于内网可达：`PRIVATE` 只控制可见性，内网拉取还需 VPC 绑定、路由与相应权限。
- VPC 绑定是实例级配置，不属于仓库创建；创建私有仓库不会自动绑定 VPC。

## 官方来源

- `ALIYUN::CR::InstanceVpcEndpointLinkedVpc`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cr-instancevpcendpointlinkedvpc
