# 弹性容器实例 ECI

弹性容器实例（Elastic Container Instance，ECI）是 Serverless 容器运行服务：无需管理底层服务器或规划容量，提供打包好的 Docker 镜像即可运行容器，仅为容器实际运行消耗的资源付费（[什么是弹性容器实例](https://help.aliyun.com/zh/eci/product-overview/what-is-elastic-container-instance)）。镜像缓存（ImageCache）把指定镜像提前制作成快照，加速拉取镜像、减少 ECI 实例启动耗时（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

本页覆盖 ROS 中镜像缓存相关的三个资源类型。通用模板语法（Parameters、Conditions、内置函数等）见 [ROS 模板结构](https://help.aliyun.com/en/ros/user-guide/template-syntax-1/)；其他 ECI 资源类型使用前查询官方资源目录核实。

## 资源选型与用途

按“缓存是否已存在、是否已知缓存 ID、要不要详情”选择：已有可用缓存优先只读复用，避免重复制作快照；已知 ID 用单数数据源查详情，ID 不确定用批量数据源筛选；没有可复用缓存才在栈内创建预热。

同一份模板需要按“是否传入已有缓存 ID”二选一时：ID 非空只读复用已有缓存，ID 为空才创建预热；互补条件、两分支互斥与统一输出取值见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。

### ALIYUN::ECI::ImageCache（创建镜像缓存）

把 `Image` 列表中的容器镜像预热为快照。适用于没有可复用缓存、需要固定镜像版本预热并把预热纳入本栈生命周期管理，或要自行控制缓存大小与保留期的场景。依赖已有交换机与安全组；拉取公网镜像还需公网出口（NAT 网关或 EIP），私有仓库需访问凭证。已确认的返回属性仅 `ImageCacheId`，其余详情需经数据源查询。容量、保留期、网络、仓库访问、必填项的参数接入与创建后变更的生效边界等判断见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。

### DATASOURCE::ECI::ImageCache（按 ID 查询单个缓存）

按 `ImageCacheId`（必填，String）只读查询**单个已存在**的镜像缓存，不创建缓存，也不能无 ID 自动枚举或发现。适用于已知缓存 ID、引用栈外已有缓存，或同栈创建后读取进度、快照、到期时间等详情。栈更新切换或沿用既有缓存引用、且外部缓存状态可能变化时，按 `RefreshOptions` 的默认 `Never`（更新时从不刷新查询）与 `Always`（更新时始终刷新查询）决定是否重新读取最新详情，避免下游继续消费旧的进度、快照、到期时间等查询结果；查询成功不等于制作完成或可复用，制作停滞与复用前校验异常的分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)；迁移取舍与只读保护边界见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。

### DATASOURCE::ECI::ImageCaches（批量查询与筛选）

批量查询镜像缓存，只读、不创建缓存。适用于 ID 不确定、需按缓存 ID/名称/资源组/快照 ID 筛选、盘点或一次获取多个缓存的场景。筛选属性全部可选，`Limit` 可限制结果条数；返回 `ImageCacheIds`（ID 列表）与 `ImageCaches`（详情列表），是列表而非单值，字段清单与单数数据源不通用。要单个缓存的完整详情时改用单数类型。先筛后查的用法见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。

## 关键操作判断

- **复用优先于新建**：镜像缓存对应一份快照，保留期间产生快照费用（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。已有缓存满足需求时用数据源查询复用，避免重复预热；复用旧缓存前先确认未过期、未被淘汰；不再使用的缓存及时清理，保留期可经创建资源的 `RetentionDays` 控制（到期后过期删除）。
- **创建前提**：拉取公网镜像必须有公网出口，镜像总大小超过缓存容量会创建失败；创建期的中转实例、云盘与快照不可删除。完整条件与排查顺序见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
- **创建后变更不原地生效**：官方资源正文所列属性的“允许更新”均为否，改镜像版本或镜像列表须另建缓存、确认制作完成后再切换引用（另建与切换分两次变更），不推断自动替换或回退。能否原地更新的判断、首次配置定稿与切换顺序见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。
- **字段来源边界**：创建资源的已确认输出仅 `ImageCacheId`；`SnapshotId`、`Progress` 等详情字段只能从数据源获取。单数与复数数据源的属性与返回清单不同，不能互相套用。外部输入的必填表达与参数字段取舍见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
- **查询成功≠缓存可用**：制作完成以 `Progress` 为准，拉取异常看 `Events`；`FlashSnapshotId` 非空不代表标准快照完成，已过期或淘汰须更换。单次未完成先按同一 ID 重查；修正配置须另建并确认完成后再切换，反复刷新或已拿到缓存 ID 都不是修复。字段到判断再到动作见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
- **同栈先建后查**：数据源查询本栈新建缓存时，用 `Fn::GetAtt` 引用创建资源的 `ImageCacheId` 建立隐式依赖，查询在创建之后执行，与资源声明顺序无关；依赖写法与条件挂接见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。
- **真实资源 ID**（交换机、安全组、已有缓存 ID 等）由调用方或用户提供，不得虚构。

## 字段核实与来源优先级

1. 先用本页与专题：已标注官方来源的类型、必填项、数量上限、允许更新与返回属性可直接采用，联网核对留给未确认的细节，不必为已确认事实重复抓取文档。
2. 未确认的细节再查官方 ROS 资源文档或 ROS `GetResourceType` 实时 schema：扩展属性、默认值与列表项结构（如 `AutoMatchImageCache` 的 ROS 默认值、`RetentionDays` 未设置时的默认策略、`AcrRegistryInfo` 列表项）不推断缺失细节。不得凭 API/SDK 参数名推断 ROS 层级或返回值；公开文档页可能仅列出基础属性，与 schema 不一致时以实时 schema 核实。
3. 查询临时失败不等于不受支持：文档或元数据查询暂不可用时，按已确认的官方事实继续，把未确认项标为待核实，不据此断言某属性或 API 不受支持。
