# 边缘安全加速 ESA（Edge Security Acceleration）

边缘安全加速 ESA 是阿里云的全球分布式边缘网络平台，基于遍布全球的边缘节点提供一站式网络加速、安全防护与边缘计算服务，边缘节点同时提供存算一体的 KV 存储能力（官方介绍：[什么是 ESA](https://help.aliyun.com/zh/edge-security-acceleration/esa/what-is-esa)）。本页面向用 ROS 管理 ESA 边缘配置数据的场景：把键值数据、自定义响应内容和名单类数据以基础设施即代码方式下发到边缘，供边缘侧业务与规则引用。本页只给出选型与操作判断，字段约束与易错边界见同目录专题。

## 核心选型

- **写入边缘可读的键值记录** → `ALIYUN::ESA::Kv`：向指定 KV 存储空间（命名空间）写入单个键值对，供边缘程序或规则读取。硬性前提：命名空间必须已存在。键名最长 512 字符，内容上限 2 MB。命名空间复用与同栈创建的取舍、容量与过期字段语义见[写入 ESA 边缘键值（Kv）](knowledge://clouds/aliyun/products/esa/esa-kv.md)；资源定义：[ALIYUN::ESA::Kv](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv)。
- **返回自定义响应内容** → `ALIYUN::ESA::Page`：创建自定义响应页面（如拦截提示、错误页、自定义 JSON 响应体），可独立创建，无已核实的外部前置资源。页面类型仅支持 `text/html` 与 `application/json`，页面内容须 Base64 编码。编码要求与只读输出边界见[配置 ESA 自定义响应页面（Page）](knowledge://clouds/aliyun/products/esa/esa-page.md)；资源定义：[ALIYUN::ESA::Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)。
- **维护 host/IP/ASN 自定义名单** → `ALIYUN::ESA::CustomList`：按类别（`host`/`ip`/`asn`）维护可复用的条目集合，供安全规则等引用，可独立创建。类别 `Kind` 创建后不可修改，条目最多 500 项。类别选择、条目上限与输出用法见[维护 ESA 自定义列表（CustomList）](knowledge://clouds/aliyun/products/esa/esa-customlist.md)；资源定义：[ALIYUN::ESA::CustomList](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-customlist)。

其他 ESA 资源类型不在本页覆盖范围，使用前查[官方 ROS 资源目录](https://help.aliyun.com/en/ros/developer-reference/list-of-resource-types-by-service)。

## 关键约束与操作判断

- 三类资源相互独立：官方资源定义未给出彼此间的属性级依赖或固有创建顺序，可在同一模板中独立创建，不要虚构跨资源 `Ref` 依赖。取值依赖用 `Ref` / `Fn::GetAtt` 表达；`DependsOn` 仅用于存在真实创建顺序、且隐式依赖（属性引用）无法表达的场景，无顺序要求时不必添加。
- 复用已有资源还是同栈创建：Kv 的命名空间两条路径都可行——复用已有命名空间时把名称经参数传入；同栈创建时用 `ALIYUN::ESA::KvNamespace` 资源并让 Kv 的 `Namespace` 经 `Fn::GetAtt` 引用其名称输出，形成隐式依赖（细节见 Kv 专题）。Page 与 CustomList 无已核实的外部前置资源，直接在目标栈内创建。
- 区分产品级约束与任务级做法：官方 schema 中的枚举、长度与数量上限（如 Page 的 `ContentType`、CustomList 的 `Kind`）是产品属性约束；场景性的模式开关、条件创建与参数枚举是任务级模板做法，不外推为产品全局限制。
- 必填属性是已覆盖部署模式的核实项：Kv 为 `Namespace`/`Key`/`Value`，Page 为 `ContentType`/`PageName`，CustomList 为 `Items`/`Kind`/`ListName`。其他部署模式的条件必填项按对应官方资源定义核对，不据摘录推断缺失细节。
- 输出引用：Page 的 `PageId`、CustomList 的 `ListId` 常作为栈输出供其他系统消费；只读输出属性不得写入 `Properties`，各资源可写属性与输出属性的区分见对应专题。

## 查询与核实入口

- 本页与专题只保留影响设计与排查的约束。未覆盖字段、条件必填项或取值语义存疑时，以官方资源定义为最终依据：用 ROS `GetResourceType`（`ResourceType` 指定为目标资源类型）查询 schema，或直接查阅上方各资源定义链接。属性摘要可能存在截断或描述错位，采用前须与资源定义页核对。
- 文档检索可用 `aliyun_doc_search(keywords="<资源类型或主题>", category_id=28850)`；环境未提供 `aliyun_api` 但暴露 `aliyun_api_doc` 等文档查询工具时，用其核对官方文档；均不可用时改用本页与专题所引官方文档等离线知识，如实标注未核实字段，不得宣称已执行云端查询或校验。
- 本页与专题是离线产品知识，只支撑模板生成与结构核对；命名空间是否存在、云端库存、配额、权限与部署结果不在验证范围内，无法确认时如实说明，不写入未经核实的取值。
