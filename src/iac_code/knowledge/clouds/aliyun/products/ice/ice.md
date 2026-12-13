# 智能媒体服务（ICE）产品入口

智能媒体服务（ICE/IMS）是面向直播与点播场景的一站式媒体解决方案，用于构建专业级媒体应用。本入口覆盖当前已核对的 ROS 类型 `ALIYUN::ICE::Category` 与 `ALIYUN::ICE::MediaInfo`：前者建立或复用媒资分类体系，后者把其他服务中已有的媒资 URL 注册到 IMS。其他 ICE 资源使用前先查官方 ROS 资源目录，不要从本入口推断产品边界。产品定位见[什么是智能媒体服务](https://help.aliyun.com/zh/ims/what-is-smart-media-services)。

## 核心选型

- 分类生命周期需要由本栈管理、后续资源要引用分类 ID，或需要组织父子层级时，采用 `ALIYUN::ICE::Category`。分类资源只维护分类元数据，不保存、上传或校验媒资文件。
- 分类已由其他栈或控制台管理且 ID 稳定时，不重复创建分类；把已有分类 ID 作为下游资源的 `CateId` 输入。
- 媒资文件已经存在于其他服务，业务需要取得 IMS `MediaId`、挂接分类或补充注册配置时，采用 `ALIYUN::ICE::MediaInfo`。该资源不创建、上传或转码媒资本体。
- 需要上传、转码或更换源文件时，先由上游存储或媒体服务完成，再把可访问 URL 传给 `InputURL`。URL 与 IMS 媒资 ID 的关联、修改和覆盖边界见[注册外部媒资到智能媒体服务](knowledge://clouds/aliyun/products/ice/media-registration.md)。
- 同栈先建分类再注册媒资时，把 `ALIYUN::ICE::Category` 的 `CateId` 传给 `ALIYUN::ICE::MediaInfo` 的 `CateId`；复用已有分类时由调用方提供分类 ID。资源输出建立隐式创建顺序，通常无需再写 `DependsOn`。
- 只注册媒资且不要求归类时可省略 `CateId`；只组织分类时不必创建 `ALIYUN::ICE::MediaInfo`。不要为了“补齐结构”而添加资源或可选属性。

## 关键约束

- `ALIYUN::ICE::Category` 必填 `CateName`；可作为 `Fn::GetAtt` 目标的返回属性只有 `CateId`、`Level`、`ParentId`。
- `ALIYUN::ICE::MediaInfo` 必填 `InputURL`；可作为 `Fn::GetAtt` 目标的返回属性只有 `MediaId`。不要把 `CateName`、`Type`、`InputURL`、`Title` 等输入属性当作输出属性。
- 同栈层级、复用既有分类、媒资挂接和创建顺序判断，分别见下方专题；涉及 `ParentId` 或 `CateId` 的引用细节不要凭底层 API/SDK 参数推断。
- ROS 离线 schema 校验只能确认结构和属性引用，不证明父分类存在、源媒资 URL 可访问、权限满足或云端创建成功。
- 未收录字段、官方摘要截断处或资料冲突，先查目标资源官方 ROS 文档或 ROS `GetResourceType` 元数据。

## 专题导航

- 分类同栈创建、复用既有分类、父子层级和输出引用：[建立媒资分类体系](knowledge://clouds/aliyun/products/ice/category-management.md)
- 外部媒资注册、分类挂接、元数据、覆盖与处理配置：[注册外部媒资到智能媒体服务](knowledge://clouds/aliyun/products/ice/media-registration.md)

## 官方来源

- [什么是智能媒体服务](https://help.aliyun.com/zh/ims/what-is-smart-media-services)
- [`ALIYUN::ICE::Category` ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category)
- [`ALIYUN::ICE::MediaInfo` ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-mediainfo)
