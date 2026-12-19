# 服务输入变更与排错（ALIYUN::PrivateLink::VpcEndpointService）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页处理既有终端节点服务的输入调整、模板迁移差异与输入/返回错误。字段事实、必填清单、参数类型映射与返回属性见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)；本页不重复属性表，只在事实已核对后判断变更与排错路径。

## 何时采用

- 已由 ROS 管理的服务需要调整输入，且要先判断原地更新、替换还是另建服务。
- 模板迁移出现字段层级、类型、必填性、参数绑定或输出引用错误。
- 只想确认某字段是否可更新，或输入来自另一资源而需要定位绑定错误。

## 依赖与核对顺序

1. 先确定目标资源是 `ALIYUN::PrivateLink::VpcEndpointService`、独立挂载还是终端节点，再定位属性所在层级；不要把同名属性当作可互换。
2. 读取[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)的字段事实，先确认属性层级、类型、必填性与可更新性。
3. 对照调用方的明确绑定：参数名、`Ref`/`Fn::GetAtt` 目标、条件分支与下游引用逐项核对，确认没有误用另一资源的输入或返回。
4. 字段事实未覆盖、版本差异或与官方资料冲突时，回查[目标资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)或官方 schema。
5. 修正后回读实际模板或配置，确认结构、类型、引用与未请求配置保持原值；结构校验不替代权限、审批、后端健康或连通性验证。

## 变更决策

- `Payer` 创建后不可更新。费用约定变化或迁移需要改付费方时，先按替换或另建服务规划，并确认新服务标识、白名单、挂载和消费侧切换；不能只改模板值后当作原地更新。
- `ConnectBandwidth` 可按明确请求原地调整，不重建服务；调整时未请求的白名单、审批、挂载与其他配置保持原值。字段含义、区间与单位见核对专题。
- `ServiceResourceType`：服务级可选属性，常见示例 `slb`/`alb`/`nlb`/`gwlb`，创建后不可更新；与 `Resource[].ResourceType` 层级不同，不能替代或平铺。只指定后端实例类型时用列表项字段；服务级类型仅在业务明确要求时设置。
- `DeletionForce`：Boolean，允许更新；`true` 强制删除，`false` 不强制删除。英文资源摘要说明即使存在终端节点连接也删除终端节点服务并标注 `False` 为默认值，中文属性表未标注默认值；删除连带范围不推断，详见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- `ZoneAffinityEnabled`：Boolean，默认 `false`，允许更新；开启后服务域名按可用区就近解析，排查见[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)。
- 服务按条件启用时，输出必须与资源分支一致；跨栈或跨账号由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入，不在消费栈重复声明服务。
- 重建服务不能假设旧标识、白名单、审批、带宽和挂载自动保留；需按新服务核对、恢复并同步消费方。

## 容易踩什么坑

- 只读取已有服务却声明 `ALIYUN::PrivateLink::VpcEndpointService`，造成重复创建。
- 把终端节点返回的关联服务标识当作新建服务自身的 `ServiceId`/`ServiceName` 输出。
- 声明 `Resource` 或 `Tags` 时漏填列表项必填字段，却误以为顶层可选属性也需要逐项补齐。
- 把服务级 `ServiceResourceType` 与 `Resource[].ResourceType` 混用，或把服务、挂载、终端节点的同名字段互相照搬。
- 把 `ConnectBandwidth` 当任意整数或保底带宽、把连续范围当枚举，或以为调带宽须重建服务；把 `User` 写成单个账号字符串。
- 开启 `AutoAcceptEnabled` 后仍不核对 `User` 白名单，把连接审批与访问授权混为一个条件。
- 把 `DeletionForce` 的 `true` 当保护开关，或把默认值与完整删除语义写成跨版本结论。
- 把 `Type: Boolean` 参数的 `AllowedValues` 写成 `["true"]`；引号会把允许值变成字符串，破坏与参数类型的一致性。
- 为表达必填给参数补写 `Required: true`；该键不参与参数验证，必填判据仍是省略 `Default`。
- 把 `Payer` 当可随时调整的运行参数，或因其他字段可更新而照搬原地修改；付费方须创建前定值，变更按不可更新边界规划。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)与[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：字段可更新性、`Payer` 取值与 `ConnectBandwidth` 语义、区间和单位。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：`Default`/`Required` 的参数验证边界与 `AllowedValues` 字面量类型。
- [ALIYUN::PrivateLink::VpcEndpointServiceAttachment ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：跨资源字段层级与返回属性核对入口。
