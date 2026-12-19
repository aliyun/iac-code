# 批量终端节点组创建条件与排查

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。参数字段纪律、Schema 查询通道与临时故障边界见[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)；只有需要云端确认监听协议、已有组或组状态时才读[运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)。

本页适用于为多地域源站在同一监听下规划多个终端节点组（监听协议可能为 HTTP/HTTPS），以及多组批量提交失败时的定位。单组/批量选型结论、组数上限、每项必填地域与输出取值沿用[主入口](knowledge://clouds/aliyun/products/ga/ga.md)，本页不重复属性表；完整属性、约束与可运行示例见[ROS `ALIYUN::GA::EndpointGroups` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)。自定义路由不使用智能路由终端节点组，见主入口。

## 何时采用与资源边界

- `ALIYUN::GA::EndpointGroups` 批量创建终端节点组，依赖已有或同栈创建的 GA 实例与监听；只建一个组用 `ALIYUN::GA::EndpointGroup`。本资源不创建实例或监听，也不是只读查询；填写现有 ID 只表达期望配置，不证明 ROS 已接管既有组，现状以只读查询和云端状态确认。
- 每组地域（`EndpointGroupRegion`）必填、应与源站地域一致；同一监听下的终端节点组必须配置不同地域（官方错误码 `RegionConflict.EndpointGroup` 说明）。
- 一次批量内组类型须一致，不支持同时创建默认（`default`）与虚拟（`virtual`）终端节点组（`ParamExclusive.EndpointGroupType`）；四层（TCP/UDP）监听不支持用批量接口创建虚拟组，需要时改用单组创建 `ALIYUN::GA::EndpointGroup`。以上依据[CreateEndpointGroups 官方接口说明](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-createendpointgroups)。

## 监听协议决定单次可提交组数

[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)在 `ListenerId` 说明中写明：**当该监听协议为 HTTP 或 HTTPS 时，每次仅支持创建一个终端节点组。**

- HTTP/HTTPS 监听下，`EndpointGroupConfigurations` 的多组列表不能作为该协议下的一次批量提交；即使项数未超过主入口的组数上限，也不代表该协议允许一次创建多组，列表长度上限只是形状约束，不放宽协议限制。
- 判断依据是**监听协议**（`ListenerId` 所指监听的协议），不是组内的后端服务协议 `EndpointRequestProtocol`（常见取值 HTTP/HTTPS），也不是监听端口或业务习惯；改后端协议、端口或组名都不能绕过该限制。
- 该限制约束的是每次创建提交的组数。不据“每次一个”推断该监听最终可拥有的组总数，也不承诺云端创建结果；累计总量、后续能否继续创建与配额以官方定义、[使用限制与配额](https://help.aliyun.com/zh/ga/product-overview/quotas-and-limits)和真实查询为准。
- 同一监听需多组且协议为 TCP/UDP 时，才按主入口的组数上限一次批量提交；单组仍用 `ALIYUN::GA::EndpointGroup`。该协议限制不要套到其他协议，也不要把批量形状上限套到 HTTP/HTTPS。

## 创建前核对顺序

1. **先核对监听协议**：取自调用方明确输入、同栈 `ALIYUN::GA::Listener` 的协议，或 [`DescribeListener`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-describelistener) 返回的 `Protocol`（见[运行时可用性查询](knowledge://clouds/aliyun/products/ga/availability.md)）；不凭端口号、后端协议或业务猜测，协议不明时真实查询或请用户确认。
2. **再核对本次目标组数**：协议为 HTTP/HTTPS 且本次目标多于一个组时，不满足单次单组限制，不能把多组列表一次性提交；先把本次目标调整为一个组，或重新核对监听选型是否满足业务，不静默改写监听协议来绕过限制。若仍规划多组，先按官方累计限制、配额与真实查询确认，不把“每次一个”理解为允许多次累计创建。
3. **核对地域与组类型**：逐项确认每组必填地域、与源站一致且同一监听下互不相同；一次批量内的组须同属一个监听（`EndpointGroupExclusive.Listener`），组类型一致。需核对监听下已有组时用 [`ListEndpointGroups`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-listendpointgroups) 按 `ListenerId` 筛选；查询为空、资源不存在与接口临时失败是不同结论。
4. **核对当前 Schema**：会话暴露元数据接口时按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)核对必填、类型与输出；未暴露或临时失败按该页处理，复用已核对静态约束并标注未确认项。

## 输入与输出核对

- `AcceleratorId` 绑定 GA 实例、`ListenerId` 绑定监听，二者必填且都不是地域 ID；地域只出现在每组 `EndpointGroupRegion`。`EndpointGroupConfigurations` 承载组配置列表，不是组 ID 列表，也不接流程开关、实例/监听 ID 或另一资源的输入。逐个资源核对调用方的明确绑定、其余参数命名规则与下游引用，防误用相邻资源输入；参数类型映射与字段纪律见[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)，本页不重复。
- 创建输出用 `Fn::GetAtt` 取 `EndpointGroupIds`，不用输入参数或 `Ref` 资源自身替代；只读查询（`DescribeEndpointGroup`/`ListEndpointGroups`）各自支持的返回属性另按当前 API 文档核对，不与创建输出混用。勿与 `ALIYUN::GA::LogStoreToEndpointGroupAttachment` 的同名输入 `EndpointGroupIds` 混淆，区分见[日志库关联专题](knowledge://clouds/aliyun/products/ga/endpoint-group-logstore-attachment.md)。
- 资源按调用方条件启用时，资源与其输出引用使用同一有效条件，沿用调用方既有条件，避免资源未启用而输出仍求值。

## 变更与更新边界

- [官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-endpointgroups)把 `AcceleratorId`、`ListenerId`、`EndpointGroupConfigurations` 的“允许更新”均标为否，所列组配置项（`EndpointGroupRegion`、`EndpointGroupType`、`EndpointConfigurations`、健康检查各项等）同样标为否；摘录未覆盖的更深层项按该资源页与当前 Schema 核对，不据摘录推断。
- 换监听、换实例或调整组配置都不是原地更新。把差异视为可能的替换操作：先比较现有配置与目标配置，按当前 Schema 评估资源重建对已有终端节点组、流量与下游引用（日志库关联、转发规则目标组）的影响，确认授权范围与回退后再变更；重复提交同一模板不能让不可更新字段生效。
- 更新栈失败或出现替换提示时，先定位是否改动上述不可更新属性，不要套用下节创建失败的地域、权重、配额顺序试探；只需调整个别组或端点时先确认变更范围，不为通过校验静默删改既有组。

## 批量提交失败排查顺序

多组批量提交失败时按此顺序定位，先区分协议单组限制与地域、权重、配额问题，按错误信息定位而不是改字段试探：

1. **先排协议与组数**：HTTP/HTTPS 监听加多组列表即命中单次单组限制（官方错误码 `ListenerProtocolIllegal.EndpointGroup`），属协议约束问题；先按上节调整目标组数或重核监听选型，改地域、权重或扩配额不能绕过。`EndPointRequestProtocolIllegal.EndpointGroup` 说的是组内后端服务协议 `EndpointRequestProtocol` 取值非法，属组配置问题，与单次单组限制分开处理。
2. **再核输入绑定与参数命名**：按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)核对明确绑定、命名规则与下游引用，检查是否误用另一资源的输入。
3. **核对地域、组类型与端点配置**：每组地域必填、与源站一致、同监听下不重复（`RegionConflict.EndpointGroup`）；组类型一致（`ParamExclusive.EndpointGroupType`）、列表项数不超主入口上限。组间分流用 `TrafficPercentage`，组内端点权重用 `Weight`（0–255），两者不互相代用：权重 0 表示停止向该端点分发流量而非删除端点，分流异常先分清是组间比例还是端点权重。端点类型以当前 Schema 与可用性查询为准；ROS 资源页把端点项的 `Type`、`Endpoint`、`Weight` 标为必填，与 API 文档的可选性不同，写模板按资源页核对。私网终端节点不能与其他类型混配（`MixedVpc.EndPoint`），公网 IP 只能是本账号在该终端节点地域内的阿里云公网 IP（`IllegalPublicIp.EndPoint`），域名终端节点未备案报 `Domain.NotFit`。逐项核对，不据记忆或相邻资源补齐。
4. **再区分配额、依赖与状态**：`QuotaExceeded.EndpointGroup`、`Resource.QuotaFull`、`QuotaExceeded.EndPoint`、`QuotaExceeded.PortOverride` 才指向配额；`NotExist.Listener`/`NotExist.Accelerator`/`NotExist.BusinessRegion`/`NotExist.ListenerPort` 指向监听、实例、地域或端口不存在，先核对 ID 与真实查询结果；`NotExist.BasicBandwidthPackage` 指向实例缺少基础带宽包，付费与绑定选型见主入口；`NotActive.Listener`/`StateError.Accelerator` 指向监听未处于 active 或实例状态不允许当前操作，先查状态确认操作前提；`NoPermission.EnableHealthCheck`/`NotSupportHealthCheck.Accelerator`/`HealthCheckPath.Illegal` 指向健康检查权限、实例能力或路径，`NoPermission.VpcEndpoint` 指向创建私网终端节点所需服务关联角色的权限。以上都不是配额问题。配额现值与可否提升以[使用限制与配额](https://help.aliyun.com/zh/ga/product-overview/quotas-and-limits)和配额中心真实查询为准，不把列表长度当配额，不虚构配额数值。
5. **异步状态与并发**：创建为异步操作，返回请求 ID 不等于创建完成；组处于 `init` 状态时只能查询，全部回到 `active` 才表示批量创建完成，用 `DescribeEndpointGroup`/`ListEndpointGroups` 确认。同一 GA 实例内不支持并发创建终端节点组；经官方限制与配额确认允许多次提交时，串行安排并等状态就绪再提交下一批。本地 JSON/结构校验通过不等于云端创建成功。工具临时故障按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)的重试边界处理，不反复提交模板代替排查。

错误码只说明当次拒绝原因，不据此推断监听最终组总数或独占规则；完整错误码与当次拒绝原因以[CreateEndpointGroups 官方错误码表](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-createendpointgroups)为准。地域、权重、配额彼此独立，各有其报错，不互相代用；查询临时失败不等于资源不存在或配额不足。
