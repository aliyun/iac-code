# Gateway 配置迁移与既有资源保护

返回[云存储网关产品入口](knowledge://clouds/aliyun/products/cloudstoragegateway/cloudstoragegateway.md)。本页处理创建之后的配置变更：把控制台已建网关的配置迁入 ROS 栈管理，或调整栈内 `ALIYUN::CloudStorageGateway::Gateway` 的规格、公网带宽、所属集群等配置。创建期的位置、类型、计费与网络选择见[规划云上与本地网关部署](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)；集群复用与查询见[查询已有网关集群](knowledge://clouds/aliyun/products/cloudstoragegateway/storagebundle-lookup.md)，本页不重复。

## 官方事实：全部属性不可更新

[官方 Gateway 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudstoragegateway-gateway)的属性表中，所有必填与可选属性的「允许更新」均为「否」，逐项列出（共 15 项，与官方属性表一致）：

- 必填（4 项）：`Category`、`Location`、`Name`、`Type`。
- 可选（11 项）：`Description`、`GatewayClass`、`PostPaid`、`PublicNetworkBandwidth`、`ReleaseAfterExpiration`、`ResourceRegionId`、`SecondaryVSwitchId`、`StorageBundleId`、`UntrustedEnvId`、`UntrustedEnvInstanceType`、`VSwitchId`。

即规格（`GatewayClass`）、公网带宽（`PublicNetworkBandwidth`）、所属集群（`StorageBundleId`）、地域（`ResourceRegionId`）、网络（`VSwitchId`/`SecondaryVSwitchId`）、计费（`PostPaid`/`ReleaseAfterExpiration`）乃至名称与描述，都不能假设修改栈模板属性即可原地调整既有网关；跨集群、跨地域搬迁同样不属于原地改配。返回值仅 `GatewayId`（网关的 ID），不能经 `Fn::GetAtt` 读回规格、带宽等配置。「允许更新」为「否」只说明属性不可更新；官方摘录未收录栈更新时的实际处理方式（拒绝报错、忽略还是替换重建）与保护策略细节，本页不预设任何替换、删除、保留或云端结果，动手前按下方清单以官方文档核实。

## 变更前核实清单

任何栈更新或迁移动作前，按顺序完成：

1. 复核属性可更新性：查官方资源文档属性表的「允许更新」列，或用 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::CloudStorageGateway::Gateway`）确认目标属性当前仍标「否」；文档可能修订，避免依赖过期结论。
2. 核实更新行为：在 [ROS 官方文档](https://help.aliyun.com/zh/ros/)的更新资源栈与变更预览（如更改集）章节，确认「允许更新=否」的属性改动在栈更新中实际如何处理、是否触发替换重建、变更前如何预览；不以其他产品资源的行为类推本资源，先在不承载业务的测试栈验证，未核实前不直接更新承载业务的网关所在栈。
3. 核实既有网关保护手段：按 ROS 官方文档确认该资源实际可用的栈与资源级保护能力（如 `DeletionPolicy` 类删除策略声明、变更预览）的适用性、配置位置与语义（更新或删除时旧网关会被删除还是保留）；摘录未收录细节，不默认栈会自动保留或释放旧网关，核实后再启用。
4. 记录现状基线并核对偏差：通过控制台或云存储网关 API 记录既有网关的规格、带宽、所属集群、交换机、计费方式与业务挂载点/iSCSI 目标，作为新建配置与切换比对的基线；把基线写回模板时逐属性绑定调用方明确指定的参数，不按参数名相近或取值相同推断绑定（`Category` 与 `Location`、网关名称与集群名称的字段区分见[部署专题](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)）；网关若曾在控制台/API 侧改动，栈记录可能与实际不一致，配置偏差的检测与纠正方式按 ROS 官方文档核实。
5. 盘点下游引用与业务依赖：客户端 NFS/SMB 挂载、iSCSI 连接，以及引用 `GatewayId` 的模板输出、下游栈与业务配置。若变更路径产生新网关，其 `GatewayId` 必然不同于旧网关，挂载与引用需同步切换，切换与回退方案事先规划。
6. 确认数据上云状态：文件网关以本地空间作热数据缓存，块网关缓存模式将缓存数据异步上云（[什么是云存储网关](https://help.aliyun.com/zh/csg/product-overview/what-is-csg)）；切换或下线前确认缓存数据已上传 OSS，避免未上云数据丢失。
7. 新网关前提：目标集群（复用或新建，见集群查询专题）与云上网络、规格约束（见部署专题）。

## 决策分支

- 更新行为与保护手段尚未核实：不直接修改栈内既有 Gateway 的属性，先完成核实清单第 2、3 项再选路径。
- 控制台已建网关迁入 ROS 栈管理（纳管）：该类型官方描述为「用于创建网关」，在模板中声明该资源是创建语义，不会自动接管控制台已建网关；把既有网关的属性写进模板不等于完成接管，以免重复新建网关。能否以及如何将既有资源导入栈管理，先按 ROS 官方文档核实支持与适用条件。未核实或不支持时，保守路径是保持控制台网关现状，栈内不声明 Gateway 创建资源，把既有网关 ID 经参数传给需要它的下游资源；核实支持且满足条件时按官方导入/迁移流程操作——纳管后属性仍受「不可更新」约束，后续配置调整依旧走本页流程。
- 调整栈内网关的规格、带宽、所属集群或地域等配置：核实确认无法原地调整后，评估「新建网关＋业务切换」路径——用新的逻辑 ID 或新栈按目标配置创建 Gateway（创建期判断与条件必填约束见部署专题），验证数据访问与业务可用、确认缓存数据上云完成后，切换客户端挂载/连接与下游引用；旧网关的保留、释放与出栈时机按业务验证结果和已核实的保护语义决定，不预设栈更新会自动处置旧网关。
- 只改栈级内容：调整输出、条件或参数元数据而不触及 Gateway `Properties` 时，不构成网关配置变更；改绑属性来源或调整条件时，调用方既有参数及其取值约束逐字保留（改绑规则见[部署专题](knowledge://clouds/aliyun/products/cloudstoragegateway/gateway-deployment.md)）；一旦改动 `Properties`，按上述分支处理。
- 只调计费、描述类字段或控制台侧改配：`PostPaid`、`ReleaseAfterExpiration`、`Description` 等同样不可更新，修改 ROS 属性不是可行的变更路径；产品侧（控制台/API）是否提供对应修改手段、改动如何与栈定义对齐，按 [CSG 产品文档](https://help.aliyun.com/zh/csg/)与 ROS 官方文档分别核实，不把控制台能力等同于 ROS 属性可更新，也不假设栈会自动跟随。
- 只想读取当前配置：资源返回值仅 `GatewayId`，规格、带宽等现状须经控制台或云存储网关 API 查询（[产品主页](https://help.aliyun.com/zh/csg/)），不从栈输出读取。

## 易错边界

- 把「改模板属性」当作「原地调整网关」：全部属性不可更新，实际更新结果必须先核实；把「允许更新=否」直接读成已确认的「替换」或「删除重建」行为同样是臆断，波及承载业务的既有网关风险最高。
- 模板通过 JSON、必填与 AllowedValues 校验不代表更新会生效：离线校验不覆盖更新语义。
- 把「允许更新=否」误读为「属性可省略」：必填与条件必填约束在创建期仍然成立，见部署专题。
- `Fn::GetAtt` 对 Gateway 只能取 `GatewayId`；规格、带宽、集群等不在其返回值中，下游需要这些值应来自参数或所用资源的官方输出（集群查询输出见查询专题），不要向 Gateway 索取。
- 网关集群数据源只能查询集群，不能查询既有网关；不能用它盘点控制台网关的当前配置。
- 新建网关是新资源：`GatewayId` 变化后，下游 `Fn::GetAtt` 引用与客户端挂载配置不会自动跟随旧网关。
- 未完成保护核实就删除旧 Gateway 资源，或改 `StorageBundleId`、`ResourceRegionId` 试图「搬集群」「搬地域」：可能波及承载业务的既有网关，先核实再操作。
- 保护机制的具体名称、配置位置与实际替换/保留行为在离线摘录中未收录，一律以官方文档为准；本页只给查询入口，不下结论。
