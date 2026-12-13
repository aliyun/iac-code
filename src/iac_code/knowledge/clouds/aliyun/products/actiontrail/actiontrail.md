# 操作审计（ActionTrail）

操作审计（ActionTrail）记录阿里云账号下通过控制台、OpenAPI、开发者工具对云产品的访问与使用行为，提供操作事件的查询与投递服务：事件可保存到日志服务 SLS 或对象存储 OSS，再做行为分析、安全分析、资源变更追踪与合规性审计（[什么是操作审计](https://help.aliyun.com/zh/actiontrail/product-overview/what-is-actiontrail)）。

## 核心选型

原生 ROS 模板用两类资源完成不同操作，先按任务确定用哪一个：

- `ALIYUN::ACTIONTRAIL::Trail`：创建跟踪，决定记录哪些事件、投递到 OSS 还是 SLS。新建审计链路或调整事件范围、投递目标时使用；命名、目标前提与角色取舍见[创建跟踪并选择投递目标](knowledge://clouds/aliyun/products/actiontrail/trail-delivery.md)（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。
- `ALIYUN::ACTIONTRAIL::TrailLogging`：只对已存在的跟踪启用或停用日志记录，本身不创建跟踪、不修改投递目标。仅切换记录状态时使用；名称传入、依赖建立与状态排查见[启用或停用跟踪日志记录](knowledge://clouds/aliyun/products/actiontrail/trail-logging.md)（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645)）。

两个会改变设计的判断：

- 投递目标不可缺省：`Trail` 的 `OssBucketName` 与 `SlsProjectArn` 至少指定其一，也可同时指定。OSS 路径只需一个可写入的存储空间；SLS 路径还需目标 Project 内名为 `actiontrail_<跟踪名称>` 的 Logstore 及投递角色（[Trail 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。
- `EventRW` 默认 `Write`，只记录写事件；审计需要覆盖读操作时必须显式设为 `Read` 或 `All`（[Trail 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。

## 复用已有资源还是同栈创建

- 账号已有跟踪、只需启停记录 → 仅声明 `TrailLogging`，跟踪名称经参数传入，并向调用方确认跟踪已存在且就绪。
- 新建跟踪并立即开始记录 → 同栈声明 `Trail` 与 `TrailLogging`，依赖建立方式见启停专题。
- 投递目标（OSS 存储空间、SLS Project）优先复用已有资源、经参数传入；确需栈内统一管理时才同栈声明，并用属性引用建立依赖。

## 关键约束

- `TrailLogging.Name` 必须与目标跟踪名称完全一致，且跟踪须先存在或同栈先行创建（[TrailLogging 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-traillogging#concept-266645)）。
- 跟踪名称 6–36 字符、以小写字母开头、同一账号内唯一（`Trail` 命名约束）；名称不合规或与已有跟踪不一致是常见部署失败原因，完整字符规则见投递专题。
- 目标是否真实存在、角色是否具备写入权限属运行时前提，离线结构校验不能确认，应向调用方核实，不宣称云端已验证。

## 查询顺序与重试

先读本页确定资源分工与关键约束，再按任务进入对应专题。专题未覆盖的属性名、必填项或取值范围，按以下顺序核实，不凭记忆或 API/SDK 参数名臆造字段：

1. `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`（以当前环境实际提供的工具为准）或 `aliyun_api_doc`（product=ROS、action=GetResourceType）。
2. 不熟悉的资源类型或属性 → `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不足 → `web_fetch` 官方文档。
3. `GetResourceType` 元数据提示“暂时不可用”属临时故障：短暂等待后原样重试一次，仍失败则如实报告临时故障并改用离线官方知识，不据此判定该 API 不受支持。在线搜索出现域名解析失败等网络问题时，不反复重试同一搜索，改用离线知识与 schema，并在结果中标注未确认项。

通用 ROS 函数、条件部署与 Outputs 规则见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范（AssociationProperty、Label、分组）见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，产品总览见[产品知识库索引](knowledge://clouds/aliyun/products/index.md)。
