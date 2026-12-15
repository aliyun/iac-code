# 视频点播 VOD

阿里云视频点播（ApsaraVideo VOD）是集音视频上传、自动化转码处理、媒体资源管理、分发加速于一体的全链路音视频点播服务，用于搭建安全、弹性、高可定制的点播平台与应用（[什么是视频点播](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)）。存储是点播媒资的落点：媒体上传、转码产物和分发都依托已接入点播的存储。在 ROS 模板中，VOD 侧最常编排的是存储管理——查询已接入的存储，或把自有 OSS Bucket 接入点播；转码、分发域名、媒资接口等其他能力以[点播产品文档](https://help.aliyun.com/zh/vod/)为准。

## 核心选型

- **先判断产品边界，再选 VOD 存储资源**：业务只需要对象存储能力时直接使用 OSS，媒资已在 OSS 不等于需要接入点播；需要实时推流和观看时选择视频直播；只有需要以上传、转码、媒资管理、分发播放为链路的点播内容库时，才选择点播存储（[什么是视频点播](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)）。场景对照与「产品选型条件、接入前提」的区别见[视频点播存储选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-storage-selection.md)。
- **复用已有存储，只读取信息**（分组 ID、存储使用率、ACL、是否默认上传等，供 `Outputs` 或下游资源引用）→ 数据源 `DATASOURCE::VOD::Storage`，按存储标识查询单个已存在存储，只读，不创建也不修改。输入、依赖、刷新策略与返回属性见[查询已有 VOD 存储](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- **把已有 OSS 自有 Bucket 纳入点播管理**（已确定使用点播，媒资在自有 Bucket 或需要 OSS 高级功能，且希望由点播统一处理与分发）→ 资源 `ALIYUN::VOD::Storage`，必填 `StorageLocation` 与 `StorageType`，有同地域、标准存储、MPS 绑定等前提。前提与配置判断见[接入自有 OSS Bucket 作为点播存储](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)。
- **同一模板先接入再查询** → 数据源的 `StorageLocation` 用 `Fn::GetAtt` 取新建存储资源的 `StorageLocation` 返回属性，既传值又形成隐式依赖；查询值不含资源引用时才需要显式 `DependsOn`。仅接入而不查询时，`ALIYUN::VOD::Storage` 自身返回属性已含 `GroupId` 等，多数输出场景无需再加数据源。片段与规则见查询专题。

## 会改变设计的约束

- 数据源的前提是目标存储已在云端存在且属于当前账号与地域；前提不满足的失败发生在部署阶段，离线 validate 通过不代表云端查询成功，也不代表权限、部署或运行时健康已验证。排查顺序见查询专题。
- 模板中的资源逻辑 ID、参数名与引用目标以调用方明确给出的为准；示例占位名仅作结构参考，不得用资源类型名替换，也不得据此重命名派生参数或 `Fn::GetAtt` 目标。具体核对顺序见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- 两类资源属性集不可混用，同名 `StorageLocation` 语义有差异（接入侧是存储地址，数据源侧是待查询存储 ID）；具体判断见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- 更新行为不同：接入侧 `StorageLocation`、`StorageType` 不允许更新，变更走资源替换；数据源侧属性允许更新，但默认不刷新（`RefreshOptions` 默认 `Never`），下游输出或资源属性依赖最新存储状态时必须显式设 `Always`。两种取值的栈更新语义、「更新后查询值不变」的排查结论见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。
- `StorageType` 的官方约束栏为「无」，已核实资料未给出枚举：落值前查[接入资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)或 ROS `GetResourceType` schema，不填猜测值。
- 本页约束仅适用于上述两类 VOD 存储资源；修改既有模板时不得据此删改其他资源。

## 共享规范与导航

- 资源引用、`DependsOn`、条件部署、常用函数与 Outputs 约定等跨产品规则见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；`AssociationProperty` 等参数元数据见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品导航见[产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)。本页与专题只保留 VOD 存储相关判断。
- 官方操作资料：[点播存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)。
