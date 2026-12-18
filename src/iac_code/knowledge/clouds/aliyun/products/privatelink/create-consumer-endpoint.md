# 创建终端节点接入

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

`ALIYUN::PrivateLink::VpcEndpoint` 用于服务使用方在自身 VPC 内创建接口终端节点，关联提供方发布的终端节点服务，并在所选可用区的交换机内生成 ENI。本页聚焦接口终端节点；完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint) 为准，操作背景见[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)。

## 资料核对顺序

- 选型与后端支持范围查产品指南；`ALIYUN::PrivateLink::VpcEndpoint` 的必填性、可更新性、取值与 `Fn::GetAtt` 返回属性查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。产品能力描述不替代字段枚举。
- 发布服务或挂载后端不在本页展开，分别进入[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。
- 文档搜索失败时，直接打开本页已列官方 schema 与产品指南链接；不要用跨产品泛搜结果替代目标资源定义。官方链接请求也失败（如 DNS 解析失败）时，停止重复同类联网请求，改用本页已注明官方来源的 schema 事实；未覆盖的约束保持待核对，不补造取值、必填性或返回属性。

## 何时采用

- 使用方要在自己 VPC 内私网访问提供方发布的服务，不经公网、不打通对端网络。
- 已取得同栈服务的 `ServiceId`/`ServiceName`，或外部服务的 ID/名称。
- 使用方 VPC、可用区交换机与安全组已准备就绪；提供方与使用方可同账号或跨账号。

只是发布服务或挂载后端时不声明本资源，见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。

## 接入哪一类服务

- **访问阿里云服务**：阿里云作为服务提供方，创建终端节点时指定官方公布的阿里云服务名称（本资源对应 `ServiceName`），不需要自己发布终端节点服务。支持接入的云服务与名称查[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)与[产品文档](https://help.aliyun.com/zh/privatelink/)，不要凭记忆拼写。
- **访问提供方发布的自定义服务**：提供方先把 CLB/ALB/NLB 发布为终端节点服务，使用方再用 `ServiceId` 或提供方给出的服务名称接入。
- **访问网络虚拟设备**：基于网关型负载均衡的场景不在本组接口终端节点资源覆盖范围内，先查[产品文档](https://help.aliyun.com/zh/privatelink/)确认资源类型。
- **地域与客户端位置**：产品支持同地域连接与跨地域连接，终端节点与终端节点服务可部署在不同地域，跨地域时提供方服务资源的可用区要求见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)；本地数据中心客户端须先通过组网产品与 VPC 建立网络连接，本组资源不创建这段连接。实际支持的地域、可用区与后端类型以目标服务和[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint) 为准。
- **访问控制**：产品文档说明通过接口终端节点访问阿里云服务时可设置终端节点策略与安全组；当前 schema 摘录只列出 `SecurityGroupId`，未列出策略属性，需要策略控制时先核对官方 schema 与产品文档，不要臆造属性名。

## 服务关联与依赖

- `VpcId` 是唯一必填属性，指向使用方已有 VPC，创建后不可更新。
- `ServiceId` 与 `ServiceName` 在 schema 中各自可选，但关联服务时按接入契约二选一、不同时填写，且创建后均不可更新。同栈用 `Fn::GetAtt` 取提供方资源输出；跨栈或已有服务用参数传入，不要在创建前写死服务名称。
- 接入前先确认目标终端节点服务的后端资源类型（CLB/ALB/NLB）：`EndpointType` 是否填写、取何值取决于该类型，决策见本页「按后端类型决定终端节点类型是否填写」。
- 跨账号接入必须先满足提供方 `User` 白名单与 `AutoAcceptEnabled` 审批策略；仅创建终端节点不代表访问已成功。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- 若同栈后端通过 Attachment 挂载且要求先挂载再接入，终端节点需显式 `DependsOn` 挂载资源；写法见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。

## 可用区与安全组

- `Zone` 是 `Properties` 下的对象列表，最多 10 个可用区；本资源没有顶层 `ZoneId` 或 `VSwitchId`。建立某可用区接入时，在列表项内成对提供 `ZoneId` 与 `VSwitchId`：

```json
{"Zone":[{"ZoneId":"<可用区ID>","VSwitchId":"<交换机ID>"}]}
```

- `Zone` 列表本身允许更新（可增删可用区条目），但条目内 `ZoneId`、`VSwitchId`、`Ip` 创建后均不可更新；调整既有可用区的交换机或指定 IP 时按替换条目处理，不要按原地更新提交。依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- `ZoneId` 必须在终端节点服务提供服务的可用区内选择，并与所选交换机所属可用区一致；`VSwitchId` 必须位于 `VpcId` 所指 VPC。高可用建议至少选择两个可用区下的交换机。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)与[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)。
- `Ip` 可选；指定时必须是该交换机内可用的私网地址，需要自动分配地址时不填写。
- `SecurityGroupId` 是安全组 ID 列表，最多 10 个；单个安全组也写成单元素列表。安全组属于使用方 VPC，管控 VPC 到终端节点 ENI 的数据通信。创建后可增删安全组，但需至少保留一个。依据[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)。

## 按后端类型决定终端节点类型是否填写

`EndpointType` 是 `Properties` 顶层可选属性，创建后不可更新；是否填写按后端服务资源类型判断，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：

- 不是必填项：不要因 schema 中存在该字段就当作必填凑齐，需求未要求时也不为默认形态主动补齐。
- 官方中文 schema 对该字段仅列出取值 `Interface`，说明其表示服务资源类型为 `slb`（传统型负载均衡 CLB）的终端节点类型。接入 CLB 后端且需求明确要求声明类型时可按 schema 填写 `Interface`；摘录未列其他取值，不能当作完整枚举或校验白名单。
- 产品层面接口终端节点可接入以 NLB、CLB、ALB 为服务资源的终端节点服务（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)场景二，后端类型支持见[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）；资源目录英文摘要对 `Interface` 的描述提到 ALB、CLB 等但语句截断。这些是产品能力描述，不是该字段按后端类型的取值枚举，不能据此把 `Interface` 泛化到 ALB/NLB 后端。
- 接入 ALB/NLB 后端时，先对照目标资源 schema 或官方完整定义核对该字段是否需要填写及可用取值；查不到依据就保持不填（可选字段），不照抄 CLB 场景写法，也不臆造 schema 未列出的取值。
- 该字段创建后不可更新：变更类型按不可更新属性处理，即替换（重建）终端节点而非原地修改，变更前评估连接中断与下游引用影响。后端类型的确认见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。

## 字段决策与输出

- `ZonePrivateIpAddressCount` 是 `Properties` 顶层可选属性，表示每个可用区 ENI 私网 IP 的数量，schema 写明设为 `1`；仅在需求明确时写入，不要为默认值主动补齐。`EndpointType` 的填写决策见上一节。
- `ProtectedEnabled` 仅在 STS 调用方式下生效；是否启用取决于调用模式与安全要求，语义见官方 schema。
- `EndpointName` 长度 2~128 个字符，以英文字母或汉字开头，可包含英文字母、汉字、数字、短划线（-）和下划线（_），创建后可更新；`EndpointDescription` 长度 2~256 个字符，不能以 `http://` 或 `https://` 开头。依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- `Fn::GetAtt` 可取 `EndpointId`、`EndpointDomain`、`ZoneDomains`、`EndpointName`、`VpcId`、`ServiceId`、`ServiceName`、`Bandwidth`、`Arn`。客户端通常使用 `EndpointDomain` 或 `ZoneDomains`；`Bandwidth` 是该连接的实际带宽。
- `Tags` 最多 20 项，用 `Key`/`Value` 表达业务标签；不要把凭据写入标签或描述。

## 外部输入与参数必填性

把已有 VPC、交换机、安全组、服务 ID/名称等外部输入声明为 `Parameters` 时，先分清「资源属性的必填性」与「参数的必填性」，两者不是同一件事：

- 参数类型跟随资源属性类型：`VpcId`、`ServiceId`/`ServiceName`、`EndpointName`、`EndpointDescription` 是字符串，用 `String`；`SecurityGroupId`、`Zone` 是列表，用 `Json`；`ZonePrivateIpAddressCount` 是数值，用 `Number`。列表属性即使只有一个元素也整体按列表传入，不拆成多个字符串参数。参数类型的完整取值见[ROS 参数（Parameters）](https://help.aliyun.com/zh/ros/user-guide/parameters)。
- schema 中只有 `VpcId` 必填，`EndpointName`、`SecurityGroupId`、`ServiceId`、`Zone` 都是可选属性；但调用方明确要求绑定某个可选属性时，仍要逐项声明参数并在 `Properties` 中 `Ref` 到它，不要因 schema 可选就省略。反过来，调用方未指定的属性不要自行补成参数或凑默认值。
- 参数的必填性由 `Default` 决定：创建资源栈时用户未传值、模板又未定义默认值，ROS 直接报错。因此表达「必填且无默认值」只需省略 `Default`。
- `Parameters` 下的 `Required` 只设定前端是否显示必填，官方写明「该参数仅在前端体现效果，并不影响参数的验证」。不要用它表达必填，也不要给已靠省略 `Default` 表达必填的参数再补 `Required`。依据[ROS 参数（Parameters）](https://help.aliyun.com/zh/ros/user-guide/parameters)。
- `VpcId` 既是必填输入属性，也在 `Fn::GetAtt` 返回属性列表中。需要终端节点实际所属 VPC 时按返回属性取值；可用返回属性以 schema 列表为准，不要臆造属性名，也不要用回读输入参数代替资源返回值。

## 容易踩的坑

- 终端节点类型是 `ALIYUN::PrivateLink::VpcEndpoint`，不要因终端节点位于 VPC 内写成 `ALIYUN::VPC::VpcEndpoint` 或混用其他命名空间。
- 不要把 `ZoneId`、`VSwitchId` 写成终端节点顶层属性；它们是 `Zone` 列表项字段。
- `EndpointType` 不是必填；不要照抄 `Interface` 到 ALB/NLB 或臆造取值；不可更新，变更按替换处理，见上文专节。
- 不要同时填写 `ServiceId` 与 `ServiceName`，也不要在服务尚未发布前臆造其名称。
- 接入阿里云服务时不要自建 `ALIYUN::PrivateLink::VpcEndpointService`，服务名称按官方列表核对。
- 可用区交集、交换机归属、IP 余量与安全组规则需在参数层面自洽；模板结构校验不验证这些运行条件。
