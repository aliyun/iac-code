# 阿里云私网连接 PrivateLink

PrivateLink 用于在阿里云 VPC 之间建立私网访问通道：服务提供方把一个或多个可用区中支持 PrivateLink 的负载均衡实例发布为终端节点服务（Endpoint Service），服务使用方在自己的 VPC 内创建终端节点（Endpoint），由 PrivateLink 在使用方交换机内生成弹性网卡（ENI）承接访问流量，不经公网、无需打通额外网络。两侧可属于不同阿里云账号：账号授权（白名单）与连接审批始终发生在服务提供方；使用方的安全组管控其 VPC 到终端节点 ENI 的通信。服务资源所在可用区与使用方交换机所在可用区必须有交集，否则无法建立可用连接。本页覆盖 ROS 模板生成与离线结构校验；地域支持、可用库存、账号权限、交换机 IP 余量、已有实例的 PrivateLink 支持能力与实际连通性需部署方另行核对，不能仅从模板推断。

## 资源选型与接入关系

| 资源类型 | 角色 | 用途 |
| --- | --- | --- |
| `ALIYUN::PrivateLink::VpcEndpointService` | 服务提供方 | 创建终端节点服务，声明服务资源、账号白名单、连接审批、默认连接带宽与计费方 |
| `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 服务提供方 | 把单个服务资源挂载到新建或已有的终端节点服务（增量挂载） |
| `ALIYUN::PrivateLink::VpcEndpoint` | 服务使用方 | 在自身 VPC 内创建终端节点，关联终端节点服务并在指定交换机中生成 ENI |

接入链路：服务资源（如已支持 PrivateLink 的 CLB，已有对象）→ 终端节点服务（提供方新建或已有）→ 终端节点（使用方新建）→ 使用方 VPC 内的 ENI 与客户端。

- 区分已有与新建：已有 CLB、使用方 VPC、VSwitch、安全组、账号 ID、外部已发布服务等已有对象用参数（`Parameters` 声明后 `Ref` 引用）传入；本栈新建的终端节点服务、挂载关系、终端节点用资源声明并以引用函数连接，不要为已有对象重复创建资源。
- 挂载方式二选一：内联 `Properties.Resource` 列表适合建服务时一次性挂载；`VpcEndpointServiceAttachment` 适合向已有服务增量挂载、服务与后端分步管理、或需要单独管理挂载关系的场景。同一后端资源只在一处声明挂载，避免重复挂载与配置漂移。
- 接入契约：使用方 `VpcEndpoint` 通过 `ServiceId` 或 `ServiceName` 关联服务，二选一，不要同时填写。同栈服务用 `Fn::GetAtt` 取服务资源的 `ServiceId` 或 `ServiceName` 建立引用；外部已发布服务由对端把服务 ID 或服务名称作为参数传入，不在本栈声明提供方资源。提供方与使用方资源可分属不同模板、不同账号，无需同栈。
- 可用区交集：服务端 `Properties.Resource[].ZoneId`（服务资源所在可用区）与消费端 `Properties.Zone[].ZoneId` 至少一个相同；消费侧 `VSwitchId` 必须属于该可用区，且位于终端节点 `VpcId` 所指 VPC。
- 责任边界：账号白名单（`User`）与连接审批（`AutoAcceptEnabled`）属于服务端配置；消费侧安全组（`SecurityGroupId`）管控 VPC 到终端节点 ENI 的流量。跨账号接入时，提供方白名单需已包含使用方账号 ID。
- 易错差异：ROS 中另有名称相近的历史类型 `ALIYUN::VPC::VpcEndpointService`，其属性写法与本页 `ALIYUN::PrivateLink::VpcEndpointService` 的 `Resource`/`User` 列表结构不同；不得把一种类型的属性结构套用到另一种类型，使用历史类型前按其目标官方 Schema 核对字段。

## 终端节点服务（提供方）

`ALIYUN::PrivateLink::VpcEndpointService` 创建终端节点服务。顶层属性在官方 schema 中均为可选；实际发布服务时按用户要求配置服务资源、白名单与审批策略。关键约束：

- `Resource` 是对象列表（最多 20 项），每项必须含 `ZoneId`、`ResourceId`、`ResourceType`；本版本文档中 `ResourceType` 仅支持 `slb`（专有网络类型且具备 PrivateLink 功能的 CLB）。`ResourceId`、`ResourceType`、`ZoneId` 不是顶层属性，不能平铺书写。
- 账号白名单属性名是 `User`（账号 ID 列表，最多 20 个账号），不存在 `UserId` 属性；单个账号授权也写成单元素列表。
- `AutoAcceptEnabled`（Boolean）控制连接审批，`false` 表示连接需提供方人工审批；`ConnectBandwidth`（Integer）为默认连接带宽峰值，取值 100~1024，单位 Mbit/s；`Payer` 取 `Endpoint`（费用由使用方承担）或 `EndpointService`（费用由提供方承担），创建后不可更新。
- `ZoneAffinityEnabled`（可用区亲和、就近解析）与 `DeletionForce`（强制删除）均为布尔。
- `ServiceResourceType` 是 `Properties` 顶层的服务级属性（与 `Resource`、`User`、`Payer` 平级），本版本文档取值 `slb`，创建后不可更新。它与列表项字段 `Resource[].ResourceType` 分属不同层级，不能相互替代，也不能把服务级取值平铺进列表项或把列表项字段提到顶层。用户只指定后端实例类型时，把该类型写入 `Resource[].ResourceType`（或 Attachment 的 `ResourceType`）；服务级 `ServiceResourceType` 是可选属性，仅在用户明确要求或目标官方 schema 要求时写入，不主动补齐。
- `Fn::GetAtt` 可取 `ServiceId`、`ServiceName`、`ServiceDomain`、`ServiceDescription`、`MinBandwidth`、`MaxBandwidth`、`Arn`。`ServiceName` 由服务发布后系统生成，是把服务按名称提供给其他账号/栈接入的句柄，不要在创建前臆造服务名称取值；使用方据 `ServiceId` 或 `ServiceName` 发起连接，客户端可据 `ServiceDomain` 构造访问地址。

完整字段表、嵌套语法与易错点见[终端节点服务字段细节](knowledge://clouds/aliyun/products/privatelink/vpcendpointservice.md)。

## 服务资源挂载（提供方）

`ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 把一个服务资源挂载到终端节点服务，适合增量挂载、服务与后端资源分步管理、或后端在服务创建后才确定的场景。三个属性全部必填且创建后不可更新（变更需替换资源）：`ServiceId`（终端节点服务 ID）、`ResourceId`（服务资源 ID）、`ResourceType`（取值 `slb`、`alb`、`nlb`）。`Fn::GetAtt` 可取 `ResourceId`、`ServiceId`、`ResourceType`。

- 本资源没有 `ZoneId` 属性，可用区由服务资源自身决定；不要从内联 `Resource` 列表项类推出该字段，也不要按 API/SDK 参数向本资源添加字段。
- 枚举差异：内联 `Resource[].ResourceType` 与 `ServiceResourceType` 本版本文档仅列出 `slb`，而 Attachment 的 `ResourceType` 列出 `slb`/`alb`/`nlb`；不得从一个资源的枚举推断另一个资源可用，挂载 CLB 之外的类型或文档未覆盖的组合前，先查目标官方 schema 确认服务侧支持情况。

完整字段表与引用示例见[服务资源挂载字段细节](knowledge://clouds/aliyun/products/privatelink/vpcendpointserviceattachment.md)。

## 终端节点（使用方）

`ALIYUN::PrivateLink::VpcEndpoint` 在使用方 VPC 内创建终端节点。关键约束：

- `VpcId`（String）是唯一必填属性，创建后不可更新。
- 关联服务时按接入契约在 `ServiceId` 与 `ServiceName` 中二选一，两者创建后均不可更新；同栈先用提供侧 `Fn::GetAtt` 返回值建立引用，跨栈或已有服务用参数传入。
- `Zone` 为对象列表（最多 10 个可用区），项内字段为 `ZoneId`、`VSwitchId`、可选 `Ip`；需要指定接入可用区时成对提供 `ZoneId` 与 `VSwitchId`，`Ip` 若指定必须是该交换机内可用的私网地址，需要自动分配地址时不填写。本资源没有顶层 `ZoneId`、`VSwitchId` 属性，可用区与交换机必须写进 `Zone` 列表项。
- `SecurityGroupId` 为安全组 ID 列表（最多 10 个），管控 VPC 到终端节点 ENI 的数据通信；单个安全组也写成单元素列表。
- `EndpointType` 按本版本文档取 `Interface`（服务资源类型为 `slb` 的终端节点类型）；`ZonePrivateIpAddressCount` 属于 `Properties` 顶层（不是 `Zone` 列表项字段），按本版本取 `1`（每可用区 ENI 私网 IP 数量）。二者在 schema 中均为可选属性，只在用户明确要求该终端节点类型或每可用区私网 IP 数量时写入，不主动补齐默认值。
- `Fn::GetAtt` 可取 `EndpointDomain`、`ZoneDomains`、`EndpointId`、`EndpointName`、`VpcId`、`ServiceId`、`ServiceName`、`Bandwidth`、`Arn`，供使用方构造客户端输出；`Bandwidth` 是该连接的实际带宽。
- 类型命名易错点：终端节点类型是 `ALIYUN::PrivateLink::VpcEndpoint`；不要因终端节点位于 VPC 内而写成 `ALIYUN::VPC::VpcEndpoint`——官方资源文档未收录该类型；文档工具暂不可用时也不得凭记忆改换命名空间或杜撰顶层字段。

完整字段表、嵌套语法与易错点见[终端节点字段细节](knowledge://clouds/aliyun/products/privatelink/vpcendpoint.md)。

## 典型场景与依赖顺序

### 场景一：提供方发布已有 CLB

1. 声明 `ALIYUN::PrivateLink::VpcEndpointService`：`Resource` 列表项引用已有 CLB 实例参数与其所在可用区参数，`ResourceType` 为 `slb`；按用户要求设置 `User`、`AutoAcceptEnabled`、`ConnectBandwidth`、`Payer`。引用部署方已有的支持 PrivateLink 的 VPC 内 CLB，可避免建立额外网络。
2. 若改用独立挂载资源，则声明 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`，`ServiceId` 引用同栈服务；两种挂载方式对同一后端资源选择一种即可。
3. 输出用 `Fn::GetAtt` 读取服务的 `ServiceId`、`ServiceName`（及需要时的 `ServiceDomain`），供使用方跨栈引用。

`Resource` 列表项的最短局部结构（占位符）：

```json
{"ZoneId": {"Ref": "<可用区参数>"}, "ResourceId": {"Ref": "<CLB实例参数>"}, "ResourceType": "slb"}
```

### 场景二：使用方在自身 VPC 接入

1. 已有 VPC、VSwitch、安全组以参数传入；声明 `ALIYUN::PrivateLink::VpcEndpoint`，`VpcId` 引用 VPC 参数。
2. 按接入契约在 `ServiceId` 与 `ServiceName` 中二选一关联服务；同栈引用提供侧返回值的最短局部结构（占位符）：

```json
{"Fn::GetAtt": ["<终端节点服务逻辑ID>", "ServiceId"]}
```

3. `Zone` 列表项提供与服务资源有交集的 `ZoneId` 和对应 `VSwitchId`，需要自动分配地址时不填写项内 `Ip`；`SecurityGroupId` 引用使用方安全组。用户明确要求终端节点类型或每可用区私网 IP 数量时，按本版本分别写入 `EndpointType` 为 `Interface`、`ZonePrivateIpAddressCount` 为 `1`；未要求时不主动补齐这两个可选属性。
4. 客户端输出用 `Fn::GetAtt` 读取 `EndpointDomain`、`ZoneDomains`、`EndpointId` 等消费侧生成属性。

跨栈/跨账号接入时，把 `ServiceId`/`ServiceName` 改为对已声明参数的 `Ref`，按接入契约传服务名称或服务 ID；不在本栈声明提供方资源。

### 依赖顺序与 DependsOn

依赖顺序：先有网络资源与后端服务资源，再创建终端节点服务并完成资源挂载，终端节点最后引用该服务及所属 VPC 等网络资源。同栈内 `Ref`/`Fn::GetAtt` 会自动推导依赖；注意终端节点引用服务、Attachment 也引用服务，二者之间默认没有先后关系。若要求“先挂载后端、再建立连接”，应让终端节点资源显式 `DependsOn` 指向 Attachment 资源。`DependsOn` 写在资源级别，与 `Type`/`Properties` 平级，最短局部结构（占位符）：

```json
{"DependsOn": "<服务资源挂载逻辑ID>"}
```

仅在不存在引用关系但仍需顺序约束时才显式使用 `DependsOn`；跨栈时服务 ID/名称改由参数传入，白名单授权与挂载完成的前提需另行说明。

## 通用生成约束

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名及未授权改动的部分同样逐字保留。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法属性（以上文各资源返回值列表为准），不能把参数或伪参数作为被取属性的资源。两类运算的合法目标不同，须分别逐项核对，不得合并为同一组合法目标。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `ZoneAffinityEnabled`、`Tags`、`ResourceGroupId`、`Zone[].Ip`）只在用户需要且满足启用条件时写入。用户以文字明确指定的取值或行为（如人工审批、指定付费方、指定带宽）须落实到对应属性并显式写入，即使取值等于服务默认值。
- 外部已有资源一律用参数表达，不写死实例 ID；外部资源的区域内归属和连接健康不能只从模板推断。模板与标签中不写入凭据，业务标签用 `Key`/`Value` 列表。
- 控制台选择器元数据 `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，取值以 ROS 官方支持列表为准，只按需求明确指定的字段和值填写。常用选择器值：VPC 用 `ALIYUN::ECS::VPC::VPCId`，可用区用 `ALIYUN::ECS::ZoneId`，交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`，安全组用 `ALIYUN::ECS::SecurityGroup::SecurityGroupId`，CLB 实例用 `ALIYUN::SLB::LoadBalancer::LoadBalancerId`，普通文本用 `String`。
- 字段查询顺序：先采用本页资源小节已核实的约束；完整字段表、嵌套语法与更多易错点用 `read_file` 读取对应资源小节中 `knowledge://` 链接的细节页；细节页缺失或不可读时，回退到本页资源小节与官方 schema，不得因缺页臆造字段。任务必需但本页与细节页未覆盖或存在版本差异的字段（如 `alb`/`nlb` 的服务侧支持、历史类型 `ALIYUN::VPC::VpcEndpointService` 的字段），生成前查询目标官方 schema（`aliyun_api_doc`，`product=ros`，`action=GetResourceType`）；元数据服务不可用时再核对文末官方文档 URL。本页与目标官方 schema 冲突时以目标官方 schema 为准；无法确认时在交付说明中如实说明，不凭字段名或 API/SDK 参数推断 ROS 层级，不臆造取值。
- 元数据服务临时不可用或文档搜索出现临时网络错误时，按工具提示稍候对同一调用重试一次；仍失败则报告临时故障并把相关字段标注为未核实，不得把 API 视为不支持，更不得凭记忆臆造资源类型或属性结构。schema 或结构校验明确返回的错误（如属性不存在、类型不符）属于确定性错误，应按目标官方 schema 修正写法，不得靠反复重试或改换命名空间绕过。典型臆造错误：把 `ALIYUN::VPC::` 历史类型名与本页 `ALIYUN::PrivateLink::` 的属性结构混用；把 `Resource` 列表平铺成顶层 `ResourceId`/`ResourceType`/`ZoneId`；把 `User` 写成 `UserId`；给终端节点写顶层 `ZoneId`/`VSwitchId`。这些写法均与本页官方 schema 不符。
- 示例仅用占位符表达最短局部结构，不固定具体逻辑 ID、端口、路径或带宽数值；单个场景的选择不能推广为产品的全局限制。

## 交付前检查（离线）

- 资源类型拼写与用户要求一致，均为官方收录的 `ALIYUN::PrivateLink::*`，未与 `ALIYUN::VPC::*` 历史类型的属性结构混用；属性与输出仅采用已核实的资源定义。
- 必填与条件必填属性齐全：`VpcEndpoint.VpcId`、`Resource` 项内 `ZoneId`/`ResourceId`/`ResourceType`、Attachment 的 `ServiceId`/`ResourceId`/`ResourceType`；未主动添加可选默认值，用户明确要求显式写入的取值（即使等于默认值）已写入。
- 逐项核对 `Ref`/`Fn::GetAtt` 表达式：`Ref` 目标为已声明资源/参数或支持的伪参数；`Fn::GetAtt` 的被取资源已声明且属性在其返回值列表内；用户指定的逻辑 ID、参数名、输出名逐字一致。
- 依赖顺序满足“服务 → 挂载 → 终端节点”；同栈引用与跨栈参数区分清楚，需要“先挂载后接入”时终端节点已显式 `DependsOn` 挂载资源；同一后端资源未在内联 `Resource` 与 Attachment 中重复声明。
- 枚举与范围符合 schema：`ResourceType`、`Payer`、`EndpointType` 取值合法，`ConnectBandwidth` 在 100~1024，列表数量不超上限；`ServiceId`/`ServiceName` 二选一；`SecurityGroupId`、`Zone`、`Resource`、`User` 均为列表；`ZonePrivateIpAddressCount` 与服务级 `ServiceResourceType` 写在 `Properties` 顶层，`ResourceType` 写在 `Resource` 列表项或 Attachment 属性内，嵌套字段路径与所属资源一致。
- 可用区交集、VSwitch 归属、安全组与 ENI 关系在参数层面自洽；输出仅使用合法的 `Fn::GetAtt` 属性；未确认字段已查询官方 schema 或如实标注。
- 模板结构校验（JSON/YAML 合法，资源类型、引用与依赖关系核对）只证明模板结构正确，不验证账号权限、白名单生效、库存、地域/可用区支持、IP 余量、部署结果或实际连通性；这些由部署方另行核对，不得在交付中宣称已验证。

## 官方来源

- 终端节点服务：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice （中文：https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice）
- 终端节点：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpoint （中文：https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint）
- 服务资源挂载：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment （中文：https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment）
- 官方模板示例（消费侧接入）：https://github.com/aliyun/ros-templates/blob/master/resources/privatelink/vpc-endpoint.yml
- 参数选择器 AssociationProperty 取值：https://help.aliyun.com/zh/ros/vpc-resources
