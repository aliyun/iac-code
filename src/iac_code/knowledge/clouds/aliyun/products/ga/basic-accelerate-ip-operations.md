# 基础型加速 IP 创建与变更

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。主入口保留选型结论；本页展开两类 ID、输出、变更与排查。Schema 查询与临时故障边界见[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)。标准型 EIP 加速地域的数量、带宽与更新约束见[加速地域配置约束与排查](knowledge://clouds/aliyun/products/ga/accelerate-region-operations.md)；基础型实例信息的只读查询入口见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

## 适用条件摘要

本资源用于创建基础型加速 IP；查询基础型实例信息用 `GetBasicAccelerator`，查询 ROS Schema 用 `GetResourceType`，不要互相替代。先区分两个绑定对象：`AcceleratorId` 是基础型 GA 实例 ID，`IpSetId` 是同一实例的加速地域实例 ID；两者均必填且不可更新，创建后经 `Fn::GetAtt` 返回 `AccelerateIpId`。

- 实例类型已确定为基础型 GA，不把本资源用于标准型 GA。
- 基础型 GA 实例与所属加速地域均已存在或已由用户确认；本次只新增加速 IP。
- 不创建基础型实例、加速地域、监听、终端节点组或转发规则，也不处理加速 IP 与终端节点的换绑。

静态约束来自 [ROS `ALIYUN::GA::BasicAccelerateIp` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)；基础型与标准型的能力边界见[什么是全球加速](https://help.aliyun.com/zh/ga/product-overview/what-is-global-accelerator)。生成与变更前仍须核对当前 ROS Schema 和真实云端状态。

## 何时采用

- 复用已有实例与加速地域时，先用 `GetBasicAccelerator` 或用户确认取得可靠 ID，再用 `GetResourceType` 查询当前 Schema；同栈创建依赖时，先确认当前 `ALIYUN::GA::Basic*` 资源链是否覆盖实例和加速地域，不在本资源上拼出缺失资源。
- 涉及加速 IP 与终端节点的关联或换绑时，改用 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation`，迁移、核对与替换评估见[基础型加速 IP 与终端节点绑定迁移与保护](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)，不在本资源添加未定义字段。
- 标准型 GA 的 EIP 加速地域使用 `ALIYUN::GA::IpSets` 及其资源链；本资源的字段、更新语义和返回属性不能与标准型互套。

## 两类 ID 与依赖

`AcceleratorId` 与 `IpSetId` 均为必填、均不允许更新，且不是同一个 ID：

| 对象 | 正确来源与用途 | 不能替代 |
|------|----------------|----------|
| `AcceleratorId` | 用户确认或真实查询得到的基础型 GA 实例 ID；同栈创建实例时取实例资源实际返回 ID | 加速地域实例 ID、监听 ID、终端节点 ID、标准型实例 ID |
| `IpSetId` | 同一基础型实例下的加速地域实例 ID；可按[官方 ROS 页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-basicaccelerateip)指引调用 `GetBasicAccelerator` 查询加速地域实例 ID；或取用户确认的真实查询结果 | 地域名、带宽包 ID、IP 地址、标准型 `IpSets` 返回值 |

创建前确认两个 ID 属于同一个基础型实例；来源冲突或缺证据时先澄清或查询，不用猜测值补齐，也不把一个 ID 同时填入两个属性。同栈创建基础型实例或加速地域时，下游引用使用对应资源实际返回的 ID；外部输入只承载用户确认或真实查询结果，不能把输入参数当作资源返回值。`GetBasicAccelerator` 的完整请求参数、返回字段和错误码以当前 API 文档为准。

## 输出与下游引用

创建后需要加速 IP 实例 ID 时，用 `Fn::GetAtt` 读取 `AccelerateIpId`，供输出或下游资源引用。该输出是基础型全球加速实例的加速 IP 实例 ID；不能用输入参数或只读查询响应代替。创建资源与只读查询各自支持的返回属性分别按对应文档核对，不把 `GetBasicAccelerator` 的响应字段当作 ROS 输出使用。

逐个资源核对调用方明确绑定的 ID、其余参数的命名用途和下游引用，防止把实例 ID、加速地域实例 ID、标准型 IpSet ID 或外部输入互相误接。保留调用方指定的既有绑定时，不因参数名相似而改接另一资源。

## 变更与换绑边界

- `AcceleratorId`、`IpSetId` 不允许更新。变更任一 ID 不能按原地修改处理；先比较原配置与目标配置，再按当前 ROS 的替换或重建路径评估入口 IP 变化、下游引用、业务切换和回退。重复提交同一模板不能让不可更新字段生效。
- 调整加速 IP 与终端节点的绑定属于本资源两属性之外的关联关系，不是修改这两个 ID 的原地更新；用 `ALIYUN::GA::BasicAcceleratorIpEndpointRelation` 时按[绑定迁移专题](knowledge://clouds/aliyun/products/ga/basic-accelerate-ip-endpoint-relation-migration.md)评估新增、切换和下线顺序。
- 基础型与标准型不能互相套用：标准型 `ALIYUN::GA::IpSets` 的 `AccelerateRegion` 列表、`Bandwidth` 下限、地域数量和线路字段不适用于 `BasicAccelerateIp`；反向同理。

## 排查顺序

1. 确认实例类型是基础型，且本次授权范围只包含新增加速 IP。
2. 分别核对 `AcceleratorId` 与 `IpSetId` 的来源和所属关系；`IpSetId` 按官方指引经 `GetBasicAccelerator` 或用户确认的真实结果核对。
3. 用 `GetResourceType` 查询 `ALIYUN::GA::BasicAccelerateIp` 当前 Schema，核对必填属性、类型、可更新性和 `Fn::GetAtt` 输出；不要用 Terraform 或另一 ROS 资源字段补缺。查询暂时不可用时如实报告，并以当前官方文档和接口状态复核；不把临时故障当作资源不存在。
4. 需要确认已有加速 IP 或避免重复时，使用当前 GA OpenAPI 文档中的只读接口，不用创建资源代替查询。
5. 创建失败时先核对两类 ID 是否混淆、是否同属一个基础型实例、目标加速地域是否存在，再核对 Schema 与查询状态。查询为空、资源不存在、无资格和接口临时失败是不同结论。
6. 部署结果以变更预览和云端状态查询确认；本地结构校验通过不等于创建成功。价格、售卖能力、云端结果和业务连通性不在本页推断。
