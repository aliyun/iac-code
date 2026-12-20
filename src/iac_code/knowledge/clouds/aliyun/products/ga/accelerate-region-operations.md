# 加速地域配置约束与排查

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。运行时地域和线路查询方法见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)。

本专题适用于通过 `ALIYUN::GA::IpSets` 为标准型 GA 实例创建、配置 EIP 加速地域。Anycast 不配置独立加速地域，基础型应查询 `BasicIpSet`，不能套用本页的属性路径。以下静态约束来自 [ROS `ALIYUN::GA::IpSets` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-ipsets)；当前账号、地域和线路是否可用仍须实时查询。

包年包月实例须先绑定基础带宽包，才能添加加速地域并分配带宽；绑定条件、换 ID 与解绑前置见[基础带宽包与实例绑定条件与排查](knowledge://clouds/aliyun/products/ga/bandwidth-package-accelerator-binding.md)。

## 创建前核对资源依赖

`ALIYUN::GA::IpSets` 创建加速地域，不是只读查询，也不创建 GA 实例、监听或终端节点组。`AcceleratorId`、`AccelerateRegion` 均为必填：`AcceleratorId` 填目标 GA 实例 ID；每个 `AccelerateRegion` 列表项必填 `AccelerateRegionId` 和 `Bandwidth`，可选 `IpVersion`（官方取值 `IPv4`、`IPv6`）和 `IspType`（常见取值 `BGP` 多线；`BGP_PRO` 与单线线路按下节资格判断）。完整属性、嵌套定义和可运行示例以官方资源页为准。

复用已有实例时 `AcceleratorId` 绑定用户确认或真实查询得到的 ID，同栈创建时绑定同栈实例的引用。`AccelerateRegion` 只接收地域配置列表，不能接其他 GA 资源的输入或流程开关，`AccelerateRegionId`、`Bandwidth` 等列表项字段不平铺为 `Properties` 顶层属性。整份列表由调用方 `Json` 参数承载时只整体引用该参数，不在模板内追加或裁剪地域项，也不改接名字相近的旧参数；盘点与授权合并在取值侧完成，取值不可见时不能断言只新增一个地域。

## 会改变设计或更新结果的约束

不能用 Schema 中较宽的列表长度或取值元数据代替官方资源页明确的产品限制：

- **地域数量**：最多创建 5 个加速地域。
- **单地域带宽**：每项 `Bandwidth` 为整数，单位 Mbps，最小 2 Mbps；低于 2 Mbps 不是有效的节省成本方式。
- **带宽总额**：各地域 `Bandwidth` 之和必须小于或等于所购基础带宽包的带宽。带宽包规格是可用总量，不是各地域可分别使用的额度；逐项满足下限仍可能因合计超包而失败。当前模式未使用基础带宽包时，按该模式的 Schema、计费和售卖规则核对，不虚构已购带宽包。
- **不可更新字段**：`AcceleratorId`、`AccelerateRegionId`、`IpVersion`、`IspType` 均不允许更新。`AccelerateRegion` 整体允许更新，不代表列表项都能原地修改；其中只有 `Bandwidth` 明确允许更新。
- **线路资格**：单线线路仅白名单用户可选，且不同加速地域支持的单线类型不同。`BGP_PRO` 并非通用默认值；官方所述默认条件仅为加速地域是中国香港，且基础型 GA 实例绑定了精品加速带宽类型的基础带宽包，不能推广到其他地域或实例组合。线路的完整定义以官方资源页为准。

变更不可更新字段前，把差异视为可能的替换操作，比较现有与目标配置，按当前 Schema 评估替换、入口 IP 变化、下游引用、业务切换与回退。不要假定修改模板即原地生效，即使字段允许更新也不表示变更无业务影响。

## 既有加速地域接管与既有资源保护

适用于实例已在运行、已有多个 EIP 加速地域，本次要把既有配置纳入模板，或只新增一个地域、只调整某地域带宽。`AccelerateRegion` 应按本次授权的完整目标清单规划（数量上限见上节），不能当作相对云端的增量追加：把“只新增一个地域”写成仅含新地域的列表，或为通过校验改写未授权地域，都可能造成既有入口被替换或配置漂移。模板里写出现有地域只表达期望配置，不证明 ROS 已导入或接管；导入路径须先确认当前 ROS 是否支持并单独验证，未验证时按新建评估重复创建与冲突。

1. **先查现状，再按授权定清单**：接管前用真实查询列出实例下全部既有加速地域及每项 `AccelerateRegionId`、`Bandwidth`、`IpVersion`、`IspType`、`IpSetId`、`State` 与入口 IP（`IpAddressList`），用 `ListIpSets`/`DescribeIpSet`，必填输入、分页与返回字段见[运行时可用性专题](knowledge://clouds/aliyun/products/ga/availability.md)；不凭显示名、记忆或旧模板猜 ID，也不用 `ListAvailableAccelerateAreas` 代替现状。现状查询按资源定位页的故障边界处理后仍失败、分页未取全或字段缺失时，停止定清单并报告缺口，不用旧模板或可用地域列表补齐。返回含 `ServiceManaged`/`ServiceId` 托管标记时按当前 API 文档确认含义，被其他服务托管或 `State` 不是 `active` 的地域先确认归属与操作窗口，不自行改写。同时按该专题核对实例绑定的基础带宽包规格。
2. **按授权范围确定目标清单，未授权项保持原值**：目标清单 = 授权变更地域的目标值 + 未授权地域按查询原值原样回填（含 `IpVersion`、`IspType`）。不为通过带宽总额、线路或 IP 版本校验改写未授权地域的 `Bandwidth`、`IpVersion`、`IspType`，也不顺手删除。`IpVersion`、`IspType` 可选但不可更新，官方除 `BGP_PRO` 的特定默认条件外未给出省略时的通用默认值，接管时显式回填查询原值，不把省略当作沿用云端现状。官方资源页未定义从列表省略既有地域时云端保留还是删除，既不假定“省略即保留”，也不假定“省略即删除”；删除既有地域是显式操作（[`DeleteIpSet`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-deleteipset) 按单个 `IpSetId`，异步），须单独授权与计划。只新增一个地域时，把新增项与现状清单合并后再按上节数量上限、单地域带宽下限与总额约束核对；已有 5 项时新增须先获显式授权删除或改用其他实例，不靠省略项腾位。新增带宽只能占用基础带宽包扣除保留地域原带宽后的余量；余量不足时停止提交，另行授权按基础带宽包与实例绑定专题评估更换带宽包的替换影响，或调整本次授权地域的带宽，不压低未授权地域凑总量。
3. **只动授权字段，不顺带改其他对象**：接管只调整授权地域允许更新的 `Bandwidth`（API 侧 [`UpdateIpSet`](https://help.aliyun.com/zh/ga/developer-reference/api-ga-2019-11-20-updateipset) 也只修改带宽，必填 `RegionId`、`IpSetId`、`Bandwidth`）；改上节所列不可更新字段按替换风险评估，入口 IP 变化会波及 DNS 解析、客户端缓存与后端白名单，先列出下游引用与回退。本次只处理加速地域，不顺带调整实例规格与付费、带宽包绑定（解绑还要求实例下先无加速地域，见基础带宽包与实例绑定专题）、监听、路由、终端节点组或转发规则，确需调整另列授权范围单独评估。逐项核对 `AcceleratorId` 与 `AccelerateRegion` 的绑定和下游引用，不误接另一资源输入或流程开关。
4. **变更预览确认增删改与替换**：提交前用 ROS [`PreviewStack`](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-previewstack) 预览，接管已有栈须传 `StackId`（与 `StackName` 只能指定其一）。预览须传本次实际参数取值（`Parameters`），未传的参数按模板默认值或 `UsePreviousParameters` 上次取值解析，`Json` 地域列表尤其如此，否则预览不代表本次变更。返回按资源给出 `Action` 判断增删改，`Replacement` 仅在 `Action=Modify` 时返回、`True` 即替换更新，`PhysicalResourceId` 仅在 `Modify`/`Remove` 时返回，用它与盘点的 `IpSetId` 对照确认动的是哪个既有地域，不预设字面相等。`IpSets` 一条资源承载整份地域列表，替换按整份列表评估入口 IP 变化，不是只替换本次改动项。核对未授权地域及实例、带宽包绑定、监听等关联资源不在预览变更项内，保留与新增地域的带宽总额仍不超过基础带宽包；预览只覆盖栈内资源，未列出的既有地域仍按现状核对。同一实例不支持并发修改或删除加速地域；地域处于 `updating`/`deleting` 时只允许查询，实例或地域状态非法会返回 `StateError.Accelerator`/`StateError.IpSet`，先等状态就绪再串行安排。预览与预期不符时回到清单修正，不重复提交以求原地生效。
5. **用官方返回值核对结果**：部署后用 `Fn::GetAtt` 读取 `AccelerateRegionIds`（地域 ID）、`IpSetIds`（官方描述为配置信息）、`IpVersions`（IP 版本），与目标清单和接管前盘点按地域 ID 逐项对齐，不靠数组下标推断，不用输入参数或 `Ref` 资源自身冒充返回（语义与解析见排查顺序第 5 步）。再用 `ListIpSets`/`DescribeIpSet` 复核带宽、IP 版本、线路、入口 IP 与 `State`，地域回到 `active`（或删除项从列表消失）才是完成。创建与只读查询的返回属性不互相套用。本地 JSON 解析或结构校验通过不等于云端已接管或已生效，未确认项如实报告。

## 创建或更新失败的排查顺序

1. **先核对带宽包与分配总额**：确认目标实例使用的基础带宽包规格及绑定关系，再按上节数量上限、单地域下限与总额约束核对更新后保留与新增的地域。不要用其他地域的剩余额度解释本地域低于下限，也不要把实例规格当作可分配带宽。
2. **再核实地域可用性**：用 `ListAvailableAccelerateAreas` 查询目标实例支持的加速地域（`AcceleratorId`、Anycast 的 `AccessMode` 按当前 API 文档传），返回地域 ID 与每个 `AccelerateRegionId` 逐项对应。
3. **核实线路与账号资格**：通过 `ListIspTypes` 按当前 API 文档提供 `BusinessRegionId`、实例类型和可选实例 ID，核对目标地域的线路和账号资格，再检查单线白名单、地域差异及 `BGP_PRO` 的特定默认条件。可选值出现在文档中不等于当前账号可选。
4. **比较更新前后字段**：若失败发生在更新或出现替换提示，定位是否改动 `AcceleratorId`、`AccelerateRegionId`、`IpVersion` 或 `IspType`。仅调整带宽时也要确认没有顺带改动这些字段，并重新检查单地域带宽和总额；涉及不可更新字段时，恢复原计划或先评估替换影响，不直接执行可能改变入口的更新。
5. **核对模板绑定与返回**：确认 `AcceleratorId` 和 `AccelerateRegion` 分别绑定目标实例 ID 与地域列表，没有误接另一资源输入。创建侧 `Fn::GetAtt` 只有 `AccelerateRegionIds`（加速地域 ID）、`IpSetIds`（官方描述为加速地域配置信息）、`IpVersions`（加速地域 IP 版本）三个属性。属性名与官方描述用词不完全一致：按调用方点名的语义在这三个属性中对应，描述写作“配置信息”不表示另有专门属性，也不构成改用 `Ref`、输入参数或只读 API 响应的理由；元素结构按实际返回解析，不预设纯字符串列表。只读查询返回的 `IpSetId`/`IpAddressList`/`State` 属于另一侧，创建与查询各自支持的返回属性分别按对应文档核对。

必填属性、嵌套类型、可更新性与返回值按[资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)核对：本页已核对的静态约束直接复用，不重复检索同一官方资源页，未覆盖项查当前 Schema 并一次性标注。工具未暴露、临时故障、查询为空与账号无资格是不同结论，按该页区分，不据失败推断能力不存在，也不断言云端已创建、已更新或具备资格。
