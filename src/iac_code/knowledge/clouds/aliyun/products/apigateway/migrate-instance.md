# 迁移网关实例配置

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

把已有专享网关实例的配置迁成 ROS 管理的新实例，或按既有配置新建 `ALIYUN::ApiGateway::Instance` 后想继续调整安全策略、名称、规格、可用区或计费安排时，先读本页：分清「创建输入」与「栈更新」两个阶段，再决定变更途径。创建取值、计费分支与标签合法性见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)；读取既有实例现状用[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)，`DATASOURCE::ApiGateway::Instance` 只读，无创建或更新语义。

## 何时采用

- **按既有配置新建**：复制环境、按现状重建，把现网实例的配置作为创建输入；迁移前确认哪些值一旦创建就锁定。
- **新建后想调整**：实例已由栈创建，想改安全策略、名称、规格、可用区或计费安排，判断能否靠栈更新原地生效。
- **只复用不接管**：只读取已有实例信息、不接管其生命周期时用数据源，不要把既有实例改写成本资源的创建输入来「接管」。
- **想靠「删旧建新」或强制删除完成配置变更**：先按下文核实顺序与既有资源保护判断，不要直接操作。

## 迁移前：先读现状，再定创建输入

- 用数据源读取既有实例的 `InstanceName`、`InstanceSpec`、`ZoneId`、`HttpsPolicy`、`PaymentType` 等只读输出作为迁移参考（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance)）；查询绑定与刷新策略见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。查询输出是查询时刻的快照，不代表已完成任何变更。
- 数据源输出含 `HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId`，可经 `Fn::GetAtt` 指向数据源作为新建实例对应必填属性的来源（形成先查询后创建的依赖），也可经调用方参数传入。规格可售与可用区支持是动态数据，仍须按[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)经 `DescribeZones` 等核对。
- **字段名与归属差异**：数据源的计费输出是 `PaymentType`，创建输入是 `ChargeType`，两者名称不同、取值对应关系官方摘录未说明，先核对两边官方定义再写，不要原样照搬；`AclId`、`InstanceRpsLimit` 等数据源独有输出不是实例资源的创建属性，不能搬进 `Properties`。
- 创建输入仍按官方枚举与条件约束核对：四项必填、`HttpsPolicy` 枚举、计费分支与周期—时长组合见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)，不要因「现网这么配」就跳过合法性核对。调用方明确指定的属性绑定、需保留的既有参数与条件复用，按该页「创建输入与参数绑定排查」逐项核对。

## 核心判断：创建可填不等于可更新

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)的属性表把「必须」与「允许更新」分成两列：创建时可填、甚至必填，不代表后续能原地更新。

- **允许更新**：顶层属性中仅 `Tags`（标签列表）。
- **不允许更新**：`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 四个创建必填项，以及 `ChargeType`、`AutoPay`、`Duration`、`PricingCycle`、`DeletionForce`。

所以「写进模板的配置都能随栈更新」不成立：安全策略、名称、规格、可用区与整套计费安排（付费类型、周期、时长、自动续费）以及强制删除开关都是创建期决策，创建前定妥，不要留到栈更新再改。

- `Duration` 通过 schema 平铺 `AllowedValues` 校验，既不代表在 `Year` 分支合法，也不代表创建后可改；周期—时长的创建前核对见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)。
- 官方 `Tags` 子属性表另把 `Key`、`Value` 标为不允许更新；顶层列表允许更新与子属性标注的组合语义（整项增删与修改既有键值的区别）证据未说明，改既有标签键值前先核实实际更新行为，不要从顶层允许更新推断子项可任意改。
- 表外属性不代表不存在或可更新。追加或变更前查官方 schema 或 ROS `GetResourceType` 的更新标记，不凭记忆或 API/SDK 参数推断 ROS 属性层级。

## 需变更时先核实 ROS 更新行为

官方表只标注允许/不允许更新，没有说明修改「不允许更新」属性时栈更新会拒绝、替换重建还是删除，也没有说明云端实例会发生什么。本页不推断这些分支，不承诺「原地生效」「自动替换」「删除旧实例」「一定报错」中的任何一种。按以下顺序决策：

1. **先分类**：只调整标签时，顶层 `Tags` 在官方表标为允许更新，项数与键值字符约束见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)；既有键值变更先按上文核实组合语义，再决定是否提交栈更新。要改其余所列属性时，不允许更新，进入下一步。
2. **核实 ROS 更新行为**：查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)的「允许更新」标注与 ROS 栈更新说明（可经 `GetResourceType` 与官方文档、控制台核对），确认该属性变更会触发什么行为与影响；证据未覆盖的分支明确说明未确认，不臆断。官方站点不可达时，本页已核对的「允许更新」标记仍可作为分类依据，但「不允许更新」的具体后果仍属未确认：不据此提交以变更这些属性为目的的栈更新，也不重复抓取同一官方页面。
3. **核实后再定变更路径**：未核实前不提交以变更这些属性为目的的栈更新。实例侧配置与创建后的计费变更途径（如按量与包年包月互转）不在实例属性表内推断，查[产品指南](https://help.aliyun.com/zh/api-gateway/)与官方计费文档。
4. **`DeletionForce` 不是更新手段**：其官方定义只描述删除行为（是否强制删除实例，含 `START_FAILED` 场景），不构成对更新行为的说明；它本身也不允许更新，不能靠改它实现配置变更，也不是「不允许更新即可删除重建」的依据。

## 切换下游前先确认新实例现状

- **先回读比对**：把下游从旧实例切到新实例前，用 `DATASOURCE::ApiGateway::Instance` 指向新建实例的 `InstanceId`，回读 `InstanceName`、`InstanceSpec`、`ZoneId`、`HttpsPolicy`、`PaymentType` 与本次迁移意图逐项比对；绑定写法与字段归属见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。数据源在栈更新时是否重新查询由 `RefreshOptions` 决定，沿用先前查询结果做切换决策前先确认查询时点。
- **回读是运维核对，不是模板交付要求**：调用方限定本次只交付实例资源时，不因此追加数据源资源、参数或输出；是否声明数据源按调用方需求决定，字段范围取舍见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)的「创建输入与参数绑定排查」。也可经官方渠道查询实例现状，结论同样只覆盖查询时刻。
- **回读不说明旧实例的处置**：查询结果只描述被查询实例，不说明旧实例已被替换、删除或停服，也不说明下游已切换；旧实例处置与引用切换按下节「既有资源保护」执行。

## 既有资源保护

- **新建是新实例，不是原地迁移**：实例资源创建的是新实例并返回新的 `InstanceId`，不修改、不接管栈外已有实例；数据源只读，也不改动被查询实例。不要假设新建会替换或删除旧实例。
- **不要为「完成更新」先删旧实例**：删除会中断已有入口与下游引用；是否删除、如何切换是业务决策，先核实 ROS 更新行为与业务影响，再经官方渠道操作。`DeletionForce` 仅用于异常实例清理（见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)），不是迁移工具。
- **确认变更目标**：提交栈更新前确认目标逻辑 ID 对应本次新建的实例，不要误改复用中的既有实例或栈中其他既有资源；保留调用方模板中的其他既有资源、参数与输出，新增实例资源不构成删改其他资源的理由。
- **下游引用逐个核对**：把下游从旧实例切到新实例时，逐项核对 `Fn::GetAtt` 的目标逻辑 ID 与属性归属（`InstanceId` 等取实例资源返回值，`InstanceName`、`HttpsPolicy`、`ZoneId`、`PaymentType` 只在数据源），不用输入参数替代返回值，避免仍引用旧实例或取错资源类型的字段。
- **迁移期间用标签区分新旧实例**：顶层 `Tags` 是官方属性表中唯一允许更新的属性，可给新旧实例打标签区分批次与归属（项数与键值字符约束见[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)）；标签只是元数据，不改变安全策略、名称、规格、可用区或计费安排，也不构成切换、迁移或删除旧实例的手段。
- **数据源不承担变更**：改栈外已有实例的配置不能靠改数据源或 `RefreshOptions` 实现，须在 API 网关功能侧变更后重新查询确认（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）；涉及访问控制时按[排查已有实例的访问控制](knowledge://clouds/aliyun/products/apigateway/acl-troubleshooting.md)核对。
- 本页约束只适用于 `ALIYUN::ApiGateway::Instance` 与 `DATASOURCE::ApiGateway::Instance`，不用于推断其他网关形态或资源，也不作为删除、修改模板中其他既有资源的依据。

## 易错边界

- 把创建必填项当可更新项：四个必填属性全部不允许更新，改它们不是「随栈更新」能解决的。
- 先照抄现状新建、再指望栈更新改成目标值：安全策略、名称、规格、可用区与计费安排都不允许更新，要调整的值须在创建输入里一次写定，数据源读到的现状只作迁移参考。
- 把「不允许更新」当作「一定替换/删除」或「一定报错」：官方表未说明，两种结论都不要承诺。
- 把顶层 `Tags` 允许更新推广到其他属性，或据 `Key`/`Value` 子属性标注断言改标签必然成功或失败。
- 把周期—时长误配留到更新期再改：`Duration`、`PricingCycle` 不允许更新，创建前按[新建网关实例](knowledge://clouds/aliyun/products/apigateway/create-instance.md)的「预付费周期—时长排查」定妥。
- 把数据源查询输出当作变更已生效的证据或实例资源的可写属性：查询是时点快照，不是变更结果。
- 把「模板已写入新配置」当作「下游可以切换」或「旧实例已处置」的依据，跳过对新实例现状的回读比对。
- 为改配置删除仍在服务的既有实例。
