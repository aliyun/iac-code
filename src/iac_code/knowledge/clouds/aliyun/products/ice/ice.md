# 智能媒体服务（ICE）ROS 资源参考

阿里云智能媒体服务 IMS（Intelligent Media Services，ROS 资源类型前缀 `ALIYUN::ICE::`）是围绕直播和点播场景，提供媒体采集、媒资管理、内容生产、制作与分发能力的一站式服务（[产品概述](https://help.aliyun.com/zh/ims/what-is-smart-media-services)）。本页是 ICE 的 ROS 资源入口，给出 `ALIYUN::ICE::Category`（媒资分类）与 `ALIYUN::ICE::MediaInfo`（媒资注册）的选型结论、依赖与引用边界；配置细节与迁移决策在同目录专题按需读取。结论依据官方文档，仅支撑模板生成与离线校验，不代表已验证云端执行、权限或部署结果。本页只约束这两个类型：不得据本页删改模板中其他产品的既有资源；ICE 其他资源类型使用前查询官方 ROS 资源目录。

## 核心选型

- 在栈内新建或配置媒资分类（含层级分类）：用 `ALIYUN::ICE::Category`。它是创建型资源，由栈负责新建与配置，不是只读查询；唯一必填属性是 `CateName`（string，分类名称），可选 `ParentId`（integer，父分类 ID，组织父子层级）与 `Type`（string，`default` 为音视频/图片分类且是默认值，`material` 为短视频素材分类），建栈时按要挂接的媒资形态定型。更新边界：`CateName` 允许原地更新；`ParentId`、`Type` 不允许更新。只新建分类、按调用方要求写属性并取分类输出时本页已足够；只有既有分类纳管、改名、改挂父分类、切换类型，或要评估替换风险与旧分类保护时，才读[媒资分类的配置迁移与既有分类保护](knowledge://clouds/aliyun/products/ice/category-migration.md)。（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category)）
- 把其他服务中已有的媒资文件注册进 IMS：用 `ALIYUN::ICE::MediaInfo`。必填 `InputURL`（一经注册不可更改）；可选 `CateId`（integer）挂接分类，该属性允许更新。它只注册 URL 与 IMS 媒资 ID 的关联，不创建、不搬运媒资文件本体，源文件须先存在。涉及媒资注册、注册期定型属性或改媒资挂接时读[媒资注册与分类挂接](knowledge://clouds/aliyun/products/ice/mediainfo-register.md)，只做分类时不必读取。（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo)）
- 复用已有分类与栈内新建：只需把媒资挂到既有分类时，直接引用既有 `CateId`（参数或已知值），不必声明 Category 资源；需要栈管理分类生命周期时才声明 `ALIYUN::ICE::Category`。既有分类纳管前先读迁移专题，评估导入与保留路径，避免重复创建或误删既有分类。
- 两类资源都不是只读查询。读取既有分类或媒资信息用 IMS 查询接口（如 GetCategories、GetMediaInfo），其返回字段集合与创建型资源的 GetAtt 输出不同，不得混用。

## 资源依赖与引用要点

- 依赖链：父分类 `CateId` → 子分类 `ParentId`；分类 `CateId` → `MediaInfo.CateId`。同栈引用写 `{"Fn::GetAtt": ["<逻辑ID>", "CateId"]}`，同时建立隐式创建顺序（先分类、后媒资），通常无需再写 `DependsOn`；仅当隐式引用无法表达顺序时才显式声明。复用既有分类时直接填其 `CateId` 数值。
- `Fn::GetAtt` 只能取同一模板已声明资源官方文档所列返回属性：`ALIYUN::ICE::Category` 为 `CateId`、`Level`、`ParentId`；`ALIYUN::ICE::MediaInfo` 为 `MediaId`。`CateName`、`Type`、`InputURL` 等输入属性不可作为 GetAtt 目标；参数与伪参数不能作为被取属性的资源。两个资源的输入与输出集合不同，不得误用另一资源的输入或输出。
- `Ref` 指向已声明资源、已声明参数或 ROS 伪参数，与 `Fn::GetAtt` 的合法目标集合不同。Outputs 读取资源实际返回属性时用 `Fn::GetAtt`，不得用 `Ref` 指向资源自身或输入参数替代返回值；输出字段按调用方要求填写，不追加未要求的字段。
- Outputs 的通用语法（`Value` 必需，`Label`、`Description`、`Condition` 可选）与 Resources 的生命周期属性（含 `DeletionPolicy`）见官方 [Outputs 文档](https://help.aliyun.com/zh/ros/user-guide/outputs)与 [Resources 文档](https://help.aliyun.com/zh/ros/user-guide/resources)。

## 核实入口与读取顺序

- 读取顺序：先用本页定类型、必填属性与可用输出，命中上面的专题触发条件才打开对应专题，不要默认通读全部专题。本页与专题中已依据官方文档核实的字段事实（必填性、取值、允许更新边界、返回属性）可直接采用，不必为再次确认这些结论重复调用元数据接口；仅对未覆盖、存在版本差异或摘录截断的字段、枚举、必填性与替换行为，查官方资源文档或 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 元数据。不据摘录推断完整枚举、默认值或替换行为，仍无法确认时如实标注待核实。
- 离线校验环境可能无法访问外网：外部抓取失败不阻塞模板生成，也不据抓取失败推断约束；官方链接保留为有网环境的核实入口。元数据接口返回「临时不可用」属暂时性故障，不是接口不受支持或字段不可核实，可改用对应资源的官方文档页核对同一字段，不因此改判资源能力。
- 涉及不允许更新属性的栈更新，先用更改集预览影响（[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)）；资源导入的标识符键名用 GetTemplateSummary 核对。决策细节见迁移专题。
- 出现输入或输出引用错误时，逐资源核对调用方的明确绑定、必填输入、引用目标与各自的返回属性列表，检查是否误用另一资源的输入或输出；分类与媒资各自的易错边界见对应专题。

## 官方来源

- 产品概述：https://help.aliyun.com/zh/ims/what-is-smart-media-services
- `ALIYUN::ICE::Category`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category
- `ALIYUN::ICE::MediaInfo`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo
- ROS 通用机制（Outputs、Resources、更改集、替换更新、资源导入）在正文与专题中就地引用官方文档。
