# 建立媒资分类体系

本文整理使用 `ALIYUN::ICE::Category` 建立或复用媒资分类的产品决策。分类资源只创建分类元数据，不创建、上传、转码或校验媒资文件。

## 何时采用

- 分类生命周期需要随 ROS 栈管理、下游资源需要稳定引用分类 ID，或业务需要建立父子分类层级时，同栈声明 `ALIYUN::ICE::Category`。
- 分类已由其他模板或控制台维护、ID 稳定且本栈不需要管理其生命周期时，不重复创建分类；由调用方提供既有分类 ID，并传给需要 `CateId` 的资源。
- 需要为短视频素材单独建模时，评估 `material` 分类；普通音频、视频和图片文件通常对应 `default`。选择依据是媒资用途，不是字段是否可填。
- 只注册媒资且不要求归类时，不必先创建分类；不要为了“统一资源形态”而补齐分类资源。

## 能力与依赖

- `CateName` 为 string 且必填。官方约束为最长 64 字节并使用 UTF-8 编码；中文等多字节字符的字节数不等于字符数。
- `ParentId` 为 integer、可选，指向已存在的父分类。同栈创建父子分类时，子分类的 `ParentId` 可引用父分类的 `CateId` 返回值；引用既有父分类时由调用方提供 ID，ID 本身不会建立 ROS 资源依赖。
- `Type` 为 string、可选。官方摘要列出的取值包括 `default` 与 `material`：`default` 是默认值，对应音频、视频和图片文件；`material` 对应短视频素材。完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category)。
- 可作为 `Fn::GetAtt` 目标的返回属性只有 `CateId`、`Level`、`ParentId`。`Level` 的取值细节官方摘要未展开，使用前查官方定义。

## 操作决策

- 同栈建立层级时，让子分类的 `ParentId` 引用父分类的 `CateId`，由属性引用推导创建顺序；不要为已经由 `Fn::GetAtt` 表达的关系重复写 `DependsOn`。
- 下游 `ALIYUN::ICE::MediaInfo` 需要挂接新建分类时，其 `CateId` 引用本资源的 `CateId`；分类与媒资分属不同栈时，传入既有分类 ID，并确认分类类型与媒资用途匹配。
- 向后续资源传递分类时优先使用 `CateId`。`CateName` 是输入属性，不能作为 `Fn::GetAtt` 目标。
- `Type` 只表达一种分类用途。官方摘要未给出“同时既是普通媒资又是短视频素材”的组合方式；若有该需求，先核对官方文档或业务分类规范，不要把多个用途写入同一字符串值。
- 可选属性仅在业务需要或条件必填时填写；不需要为了“字段完整”而显式补齐默认值。

## 易错边界

- `ParentId` 和 `CateId` 是分类 ID，不是分类名称、子分类逻辑 ID 或父分类逻辑 ID；不能用 `CateName` 或对名称的引用替代 ID。
- 复用既有分类时，传入的 ID 应符合 integer 类型和目标分类的实际状态；ROS 离线校验不能确认云端分类存在或层级有效。
- 取 `CateName`、`Type` 作为输出属性会让引用无效；输出范围只以官方资源文档列出的返回属性为准。
- 分类名称重复是否受业务唯一性约束，官方摘要未展开；设计前核对官方文档或既有业务规则。
- 本页未列出字段、版本差异或摘要截断处，先查[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category)或 ROS `GetResourceType`，仍无法确认时保留待核实状态。

## 来源

- [`ALIYUN::ICE::Category` 官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ice-category)
- 产品职责与组合选择：[智能媒体服务（ICE）产品入口](knowledge://clouds/aliyun/products/ice/ice.md)
