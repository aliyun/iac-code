# 创建跟踪并选择投递目标

## 能力与适用范围

`ALIYUN::ACTIONTRAIL::Trail` 创建一条跟踪，把账号操作事件持续投递到 OSS 存储空间或日志服务 SLS Project（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。需要定义事件记录范围与投递去向时使用；跟踪已存在、只需启停记录时改用[启用或停用跟踪日志记录](knowledge://clouds/aliyun/products/actiontrail/trail-logging.md)，不要重复创建同名跟踪。

本资源全部属性直接位于 `Properties` 下，为标量字段，无嵌套配置对象或列表项；不要凭 API/SDK 参数名推断 ROS 属性层级。属性全集与精确约束以官方资源文档和 ROS `GetResourceType` 为准，离线摘要中被截断的约束以官方 schema 为准，未确认的字段不写入。

## 决策：投递到 OSS 还是 SLS

官方条件必填：`OssBucketName` 与 `SlsProjectArn` 至少指定其一，也可同时指定；两者单独看均为“可选”，但投递目标整体不可缺省，该约束可在模板结构层面静态检查（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。

- OSS 路径：适合低成本归档与离线下载分析。目标存储空间须先存在且可写入；`OssBucketName` 长度 3–63 字符，以小写字母或数字开头，可含小写字母、数字、短划线（`-`），bucket 命名约束会反向影响命名设计。需要按目录归类事件文件、或多条跟踪共用同一存储空间时设置 `OssKeyPrefix`：长度 6–32 字符，以英文字母开头，可含英文字母、数字、短划线（`-`）、正斜线（`/`）和下划线（`_`）。
- SLS 路径：适合实时查询与行为分析。`SlsProjectArn` 指向目标 Project，且同一 Project 下需有名为 `actiontrail_<跟踪名称>` 的 Logstore，并核对投递角色权限；前提不满足时跟踪可能创建成功，但投递在运行时失败。
- 复用已有目标与同栈创建：复用已有 Bucket/Project 时经已声明参数传入名称或 ARN，存在性与可写性离线不可验证，须向调用方确认；同栈声明目标资源时用属性引用（`Ref`/`Fn::GetAtt`）建立依赖，保证目标先就绪。
- 任务明确限定属性集合、无法满足“至少其一”时：按任务约束生成，在交付说明中报告该偏差及运行时影响（只写 `Name` 的模板虽为合法 JSON，但投递无法建立），不添加未授权属性，也不宣称满足完整 schema；这不改变产品自身的条件必填约束。

## 决策：投递角色怎么给

- `SlsWriteRoleArn` 省略时，操作审计通过服务关联角色创建所需资源；显式指定时，同账号投递要配置对应的服务关联角色权限，跨账号投递要为该角色绑定投递所需的系统权限策略（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。
- `RoleName` 为操作审计关联角色名称，schema 描述的默认值为 `serviceroleforactiontrail`；官方帮助页与 schema 使用的默认角色名不一致，依赖特定角色前先核对目标账号中的实际配置，不要按记忆假定某一默认值可用。

## 决策：事件范围与跟踪命名

- `EventRW` 取值 `All`/`Read`/`Write`，默认 `Write` 只记录写事件；审计需要覆盖读取行为时必须显式改值，不能依赖默认（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-actiontrail-trail#concept-266635)）。
- `Name` 必填：长度 6–36 字符，以小写字母开头，可含小写字母、数字、短划线（`-`）和下划线（`_`），即 `^[a-z][a-z0-9_-]{5,35}$`；同一账号下跟踪名称须唯一。参数化命名时同步设置 `MinLength: 6`、`MaxLength: 36` 与该 `AllowedPattern`，把命名错误拦截在参数校验阶段。
- 名称会进入 SLS Logstore 命名（`actiontrail_<跟踪名称>`）和下游 `TrailLogging` 的引用，定名后避免中途改名；改名后须重新核对 Logstore 对应关系。

最小局部片段（复用已有 bucket，其余属性按需添加，参数与逻辑 ID 以任务指定为准）：

```json
"Properties": {
  "Name": {"Ref": "TrailName"},
  "OssBucketName": {"Ref": "ExistingBucketName"}
}
```

## 输出与易错边界

`Fn::GetAtt` 可用输出仅 `Name`，常用来给同栈 `TrailLogging` 建立依赖：`{"Fn::GetAtt": ["<TrailLogicalId>", "Name"]}`，引用本身即建立“先建跟踪、后启记录”的顺序。

- 两个投递目标都省略，违反“至少其一”。
- 跟踪名、Bucket 名或前缀的长度、首字符不合规（如前缀不足 6 字符、跟踪名以数字开头）。
- SLS 投递缺 Logstore 命名约定或角色权限，跟踪创建成功但投递失败。
- 以为 `EventRW` 默认记录全部事件，漏掉读事件审计。
- 写入未经核实的属性名、枚举或取值范围。
- 投递目标真实存在、角色具备写入权限属运行时前提；离线结构核对通过不代表这些前提已验证或部署成功。
