# 弹性容器实例 ECI

弹性容器实例（Elastic Container Instance，ECI）是 Serverless 容器运行服务：无需管理底层服务器或容量规划，提供打包好的 Docker 镜像即可运行容器，仅为实际消耗的资源付费（[什么是弹性容器实例](https://help.aliyun.com/zh/eci/product-overview/what-is-elastic-container-instance)）。镜像缓存（ImageCache）把指定镜像预先制作成快照，加速镜像拉取、缩短 ECI 启动耗时（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。

**查阅顺序**：本页已列全下列类型的必填项、批量查询属性与批量顶层 `Fn::GetAtt` 目标；已知 ID 或受支持线索的只读查询据此接线，不必为确认 schema 打开专题或官方页。仅单查返回字段、名称匹配取舍、复用判据、创建前提、重查/截断或排障读对应专题。未列字段或来源冲突查官方资源定义或 ROS `GetResourceType` 实时 schema；文档搜索/抓取失败（含 DNS 解析失败）不重试同一查询、不全库 grep 找字段，按本页与已列官方链接继续，不跨资源猜字段。参数命名、格式版本等通用模板约定由调用方规范给出，资源定义不规定参数名，不在本产品库或跨产品检索。

## 资源选择

| 场景 | 选择 | 关键依赖或条件 |
| --- | --- | --- |
| 栈内新建或确需变更 | `ALIYUN::ECI::ImageCache` | 必填 `Image`、`ImageCacheName`、`SecurityGroupId`、`VSwitchId`，依赖已有安全组与交换机；公网出口、私有仓库、容量与保留期见[创建并预热镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-create.md)。输出仅 `ImageCacheId`，官方所列创建属性不可原地更新，变更须另建切换。[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eci-imagecache)。 |
| 已知缓存 ID、调用方未指定类型，读单份详情 | `DATASOURCE::ECI::ImageCache` | 必填 `ImageCacheId`，不能无 ID 枚举；返回字段与复用判据见[查询与复用已有镜像缓存](knowledge://clouds/aliyun/products/eci/image-cache-lookup.md)。[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecache)。 |
| ID 不确定，或调用方指定批量类型 | `DATASOURCE::ECI::ImageCaches` | 只读批量定位；六个查询属性全部可选、**无必填项**：`ImageCacheId`、`ImageCacheName`、`SnapshotId`、`ResourceGroupId`、`Limit`、`RefreshOptions`，`Properties` 只绑定调用方给出的线索。顶层 `Fn::GetAtt` 仅 `ImageCacheIds`（ID 列表）与 `ImageCaches`（详情列表），仅需 ID 列表取 `ImageCacheIds`。仅以名称为线索时先分清精确还是包含：官方未证实匹配语义，完整名称可作筛选线索，部分名称不得假定包含筛选、须先补齐受支持线索，见[镜像缓存批量查询筛选](knowledge://clouds/aliyun/products/eci/image-cache-batch-filter.md)。[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-eci-imagecaches)。 |
| 仅需本栈新建缓存的 ID | `Fn::GetAtt` | 直接取创建资源的 `ImageCacheId`，不必引入数据源。 |

## 关键约束与操作判断

- **复用优先于新建**：缓存对应快照并产生快照费用；先比对配置与状态，可用才只读复用，不再使用及时清理，保留期用 `RetentionDays`（[管理镜像缓存](https://help.aliyun.com/zh/eci/user-guide/manage-an-image-cache)）。变更须另建、确认完成、切换引用、再处置旧缓存。
- **数据源不接管生命周期**：两个 `DATASOURCE` 类型均只读；`RefreshOptions` 只控栈更新重查（默认 `Never`，不涉及重查可不写），不创建、修改、删除或续期缓存。`Limit` 达上限不等于穷尽，重查与切换见[镜像缓存查询刷新与切换](knowledge://clouds/aliyun/products/eci/image-cache-refresh.md)。
- **条件化只读查询**：数据源与消费其返回值的输出挂接同一条件，避免条件不成立时引用未创建资源（[Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- **查询成功、制作完成、可复用分开判断**：批量只用于找候选，可用性以逐个单查为准；进度、到期、淘汰与拉取异常的分诊见[镜像缓存制作停滞与复用异常排查](knowledge://clouds/aliyun/products/eci/image-cache-troubleshooting.md)。
- **外部输入与真实 ID**：交换机、安全组、已有缓存 ID、镜像值由调用方或用户提供，不得虚构；经无 `Default` 的 String 参数用 `Ref` 绑定，不写 `Default` 即表达必填（未传值 ROS 报错）。调用方明确指定的绑定直接 `Ref` 该参数，不另设同义参数，也不改用其他资源的输入。`Required`、`Label` 仅前端展示、不参与校验，勿为标记必填补写 `Required: true`（[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
