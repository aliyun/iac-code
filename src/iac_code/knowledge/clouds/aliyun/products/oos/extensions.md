# OOS 扩展程序目录与 ECS 实例软件包状态

查我的扩展程序（如 MySQL）用 `oos/ListTemplates`，`TemplateType=Package`、`ShareType=Private`。

OOS 自定义扩展对应软件包模板。调用 `aliyun_api` 时指定 `product=oos`，ROS 的同名接口查的是资源栈模板。

查公共扩展另起一次 OOS `ListTemplates` 查询，用 `TemplateType=Package`、`ShareType=Public`，从第一页开始。公共目录有某个软件包，不能证明用户创建过同名扩展，也不能证明某台 ECS 已安装。

## 分别查完每个目录

1. 每个目录从无 `NextToken` 的请求开始。私有与公共目录的令牌不能通用。
2. 每次只看刚收到的响应。没有 `NextToken` 或值为空就结束该目录的查询。即使另一目录有多页，也不能为当前目录补查一页。
3. 有非空令牌才原样带入下一次请求，保留地域、包类型、共享范围和其他过滤条件。令牌不是页码，不能推算或自行构造。
4. 如果无权，停止查询该目录，不要去掉 `ShareType` 改查所有模板。明确说明哪个范围无法确认。

## 查目录

- 先确认对象和地域。ROS 私有资源类型注册、OOS 扩展程序、实例上的软件是不同对象。当前页面只能提供线索，歧义影响查询时先澄清。按猜测的接口名查不到文档，不能据此否定查询能力。
- 用 OOS `2019-06-01` 的 [ListTemplates](https://help.aliyun.com/zh/oos/developer-reference/api-oos-2019-06-01-listtemplates) 读取 `Templates`。按名称找包可用 `TemplateName` 模糊筛选。要忽略大小写或兼顾别名时，两个目录均省略名称筛选，逐页核对实际名称。
- 分开说明各目录的命中情况。只有查完匹配范围才能说该账号、地域的对应目录未找到。无权、查询中断或地域未确定时说明哪部分无法判断，不把公共结果当作私有结果。

## 查实例

用户追问某台 ECS 时，确认实例 ID 和地域，用 [ListInstancePackageStates](https://help.aliyun.com/zh/oos/developer-reference/api-oos-2019-06-01-listinstancepackagestates) 传 `InstanceId` 查 `PackageStates`，按实际状态说明托管包是否安装。托管记录为空不能排除 ROS 初始化脚本或手动安装。核对脚本内容、执行结果和实例内软件或服务状态，区分计划安装和实际安装。

参见[安装和管理 ECS 扩展程序](https://help.aliyun.com/zh/oos/use-cases/use-skill-to-install-and-manage-ecs-extensions)。
