# 边缘安全加速 ESA（Edge Security Acceleration）

ESA 将配置与安全加速能力下沉到边缘节点。本页是 ESA 相关 ROS 资源的产品入口，覆盖边缘 KV 存储、自定义响应页面、自定义列表、页面 URL 观测与等候室排队规则；仅支撑模板编写与离线校验，不表示云端库存、账号权限、配额、可部署性或运行时健康已验证。ROS 模板通用结构、常用函数与条件部署见 [ROS 模板通用指南](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 核心选型

按业务操作取舍，不要为凑齐资源类型而添加用户未要求的资源：

- 在边缘存放轻量配置或开关：用 `ALIYUN::ESA::Kv`。先决定复用已有命名空间（只声明 `Kv`，名称由参数传入）还是同栈新建（加 `ALIYUN::ESA::KvNamespace`）；只需容器本身时只声明命名空间，不必附带键值。
- 需要边缘返回自制响应页面：用 `ALIYUN::ESA::Page`；维护 host/IP/ASN 类别名单：用 `ALIYUN::ESA::CustomList`。两者相互独立，与 KV 链路无已核实依赖。
- 监测已接入站点的页面 URL：用 `ALIYUN::ESA::UrlObservation`，面向“已确定的 ESA 站点 + 待监测页面 URL”。
- 大促、抢票等高并发入口，流量可能超出源站承载能力、需要在边缘侧排队放行：用 `ALIYUN::ESA::WaitingRoomRule`，前提是站点已接入 ESA 且等候室已存在；排队行为细节以官方文档为准。

## 资源概览

| 资源类型 | 用途 | 操作专题 |
| --- | --- | --- |
| `ALIYUN::ESA::Kv` | 在指定命名空间下写入一条边缘 KV 键值记录 | [边缘 KV 存储](knowledge://clouds/aliyun/products/esa/esa-kv-storage.md) |
| `ALIYUN::ESA::KvNamespace` | 创建边缘 KV 命名空间，作为 `ALIYUN::ESA::Kv` 写入键值的前置容器 | [边缘 KV 存储](knowledge://clouds/aliyun/products/esa/esa-kv-storage.md) |
| `ALIYUN::ESA::Page` | 创建自定义响应页面 | [自定义响应页面与自定义列表](knowledge://clouds/aliyun/products/esa/esa-custom-page-and-list.md) |
| `ALIYUN::ESA::CustomList` | 创建自定义列表，列表类别由 `Kind` 指定（`host`、`ip` 或 `asn`） | [自定义响应页面与自定义列表](knowledge://clouds/aliyun/products/esa/esa-custom-page-and-list.md) |
| `ALIYUN::ESA::UrlObservation` | 为指定站点（`SiteId`）下待监测的页面 URL 创建观测配置，SDK 接入方式由 `SdkType` 指定（`automatic` 或 `manual`） | [页面 URL 观测](knowledge://clouds/aliyun/products/esa/esa-url-observation.md) |
| `ALIYUN::ESA::WaitingRoomRule` | 为已有等候室配置边缘排队规则，用于高并发入口的放行控制 | [等候室排队规则](knowledge://clouds/aliyun/products/esa/esa-waiting-room.md) |

## 资源关系与依赖

- `Kv` 的 `Namespace` 填命名空间名称（不是 `NamespaceId`），须与创建时指定的名称一致；命名空间可为外部前置依赖，也可同栈新建，两种引用写法与创建顺序见 KV 专题。
- `Page`、`CustomList`、`KvNamespace` 均可独立创建；官方摘要未给出它们与 `Kv` 之间的属性级依赖或固有创建顺序，不要虚构跨资源 `Ref` 依赖。`CustomList` 被其他资源或规则引用的方式摘要未覆盖，使用前核对官方文档。
- `UrlObservation` 的 `SiteId` 指向已存在站点（integer，`Number` 参数）；站点的 ROS 资源类型未经核实，不得虚构站点资源及其引用。
- `WaitingRoomRule` 同时依赖已存在的站点（`SiteId`）与等候室（`WaitingRoomId`）；等候室的 ROS 资源类型与创建接口摘要未列出，默认由参数传入，确需同栈创建先查官方资源目录。
- 取值依赖用 `Ref` / `Fn::GetAtt` 表达；`DependsOn` 仅用于存在真实创建顺序且隐式依赖无法表达的场景，指向已声明资源的逻辑 ID。

## schema 查询与校验边界

- 本页未覆盖或标注待核实的字段，用 ROS `GetResourceType` 查询官方 schema，`ResourceType` 逐字填完整资源类型名（如 `ALIYUN::ESA::WaitingRoomRule`）；文档检索用 `aliyun_doc_search`（category_id=28850）。
- 可写属性与输出属性不得互推；API/SDK 入参名不是 ROS 属性名；查询结果与本页不一致时以官方 schema 为准，并在交付说明中标注差异。
- `GetResourceType`、`ValidateTemplate` 等元数据查询与官方文档检索/抓取报“临时不可用”、域名解析失败等瞬时错误时，短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，不得据此判定接口或资源类型不受支持，也不得当作官方文档不存在。
- 重试后仍不可用时降级为按本页与官方来源做离线校验并如实说明，不猜测字段值，不宣称已执行云端查询或校验。离线校验仅证明语法与结构；资源存在性、配额、权限与部署结果不在验证范围。

## 官方来源

- `ALIYUN::ESA::Kv`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv
- `ALIYUN::ESA::KvNamespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kvnamespace
- `ALIYUN::ESA::Page`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page
- `ALIYUN::ESA::CustomList`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-customlist
- `ALIYUN::ESA::UrlObservation`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-urlobservation
- `ALIYUN::ESA::WaitingRoomRule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-waitingroomrule
- 命名空间创建接口（摘要拼作 `CreatevNamespace`，名称以该文档为准）：https://help.aliyun.com/document_detail/2850317.html
