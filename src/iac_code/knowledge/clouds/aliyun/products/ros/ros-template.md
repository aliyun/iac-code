# ROS 模板最佳实践

## 常用资源

- ALIYUN::ECS::VPC: 创建专有网络
- ALIYUN::ECS::VSwitch: 创建交换机
- ALIYUN::ECS::SecurityGroup: 创建安全组（同时支持安全组规则）
- ALIYUN::ECS::InstanceGroup: 创建N个ECS实例（通过 `MaxAmount` 指定数量）
- 部署时随机生成密码或名称，用 `ALIYUN::RandomString`（`length`、`character_classes`），通过 `Fn::GetAtt: [资源名, value]` 引用随机密码或随机字符串。`GetResourceType` 可能拒绝该两段式类型，可用 ROS `ValidateTemplate` 验证。`AutoCompleteInput` 仅用于表单填值。

## 在实例中执行命令

**不要使用 UserData + WaitCondition**。根据场景选择：

- **自定义命令** → `ALIYUN::ECS::RunCommand` + `CommandContent`
- **公共命令** → `ALIYUN::ECS::Invocation` + `CommandName`

### 私网实例安装软件

先核对实例到软件源的出网路径。公网负载均衡只提供入口。保留现有可用源，尤其是公共镜像预置的内网源。[阿里云软件源](https://help.aliyun.com/zh/ecs/user-guide/manage-and-use-linux-software-repositories) 中 `mirrors.aliyun.com` 需要公网出口，ECS 可用内网地址 `http://mirrors.cloud.aliyuncs.com`。没有可达源时说明需要的仓库或网络条件，不擅自增加付费出口。

按发行版、版本和架构选仓库。Ubuntu x86_64 使用 `/ubuntu/`，ARM 核对 `ubuntu-ports`。检查实际启用的 `/etc/apt/sources.list` 和 [Ubuntu 24.04 默认的 deb822 文件](https://documentation.ubuntu.com/release-notes/24.04/) `/etc/apt/sources.list.d/ubuntu.sources`。两种文件可能只存在其一，改写和校验都只读现存文件，不能因缺少另一种格式而判定无源。需要换源时同时处理主仓库和安全更新源，保留套件、组件和签名校验。刷新索引并检查安装结果，失败时让同步命令以非零状态退出。

### RunCommand 等待长任务

需要根据任务结果决定资源是否成功时，保留 `Sync: true`。对 systemd 的 `Type=oneshot` 服务，普通 `systemctl start` 会等主进程结束，后置轮询无法及时输出进度或限制等待时间。

1. 启动前记录等待起点，检查本轮状态。服务已在启动或运行时接续观察，避免重复提交。需要启动时用 `systemctl start --no-block` 或等价方式，提交失败立即报错，入队成功只表示请求已接受。
2. 定期检查服务状态和本轮完成标记，按已用时间输出进度。处理排队中、执行失败和成功退出，排除旧标记，确认本轮成功后才执行后续步骤。
3. 内层等待上限应小于外层 `Timeout`，给准备和收尾留出时间。超限时以非零状态退出，说明后台任务是否继续运行及如何查看状态。停止等待与终止服务是两个操作。

参考 [systemctl 启动选项](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html#--no-block) 和 [oneshot 启动语义](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html#Type=)。

### Web 服务初始化与健康检查

多发行版镜像安装 Nginx 后，首页和健康检查文件都要写到实际接收请求的站点。Ubuntu 和 RPM 系软件包的默认目录可能不同。用 [`nginx -T`](https://nginx.org/en/docs/switches.html) 核对监听端口、默认站点、匹配的 `location` 和 `root`。

全新实例只需提供静态文件时，优先复用生效的默认站点。若显式配置统一根目录，检查主配置和所有包含文件，避免在同一监听地址和端口重复声明默认站点或同名站点。[默认站点由监听地址和端口决定](https://nginx.org/en/docs/http/request_processing.html)，单写 `server_name _` 不能保证接收探测请求。不要覆盖已有业务站点。

同步命令先用 `nginx -t` 检查配置，再启动或重载服务。按负载均衡的后端协议、端口、路径和 Host 在实例内发起请求，分别验证首页内容和健康检查的预期状态码及响应。仅进程存活或打开欢迎页不能证明服务就绪。重试应有上限，验证失败以非零状态退出，让 `Sync: true` 的初始化任务报错。

### 命令示例

```yaml
# 自定义命令
RunSetup:
  Type: ALIYUN::ECS::RunCommand
  Properties:
    InstanceIds:
      - !Ref WebServer
    Type: RunShellScript
    Sync: true
    Timeout: 600
    ContentEncoding: PlainText
    CommandContent: |
      #!/bin/bash
      yum install -y nginx
      systemctl enable nginx
      systemctl start nginx

# 公共命令
InstallOpenClaw:
  Type: ALIYUN::ECS::Invocation
  Properties:
    InstanceIds:
      - !Ref WebServer
    CommandName: ACS-ECS-InstallOpenClaw-for-linux.sh
    Sync: true
    Timeout: 600
```

### 嵌套栈

```yaml
Resources:
  NetworkStack:
    Type: ALIYUN::ROS::Stack
    Properties:
      TemplateBody:
      Parameters:
        CidrBlock: 192.168.0.0/16
```

## 条件部署

对布尔表达式取反时，[Fn::Not](https://help.aliyun.com/zh/ros/user-guide/function-not) 直接接表达式。例如判断可选参数非空可写 `HasValue: {Fn::Not: {Fn::Equals: [!Ref OptionalId, '']}}`。把比较结果再包一层列表（如 `!Not [!Equals [!Ref OptionalId, '']]`）会导致两个输入分支都得到假。

也可先定义 `IsEmpty: !Equals [!Ref OptionalId, '']`，再写 `HasValue: {Fn::Not: IsEmpty}`。单元素条件名列表 `!Not [IsEmpty]` 也有效。对可选资源分别用空值和有效值核对 `Fn::If` 的实际结果，不能仅凭模板校验通过判断分支正确。

通过 Conditions 实现环境差异化：

```yaml
Conditions:
  IsProd: !Equals [!Ref Env, prod]
Resources:
  ProdBucket:
    Type: ALIYUN::OSS::Bucket
    Condition: IsProd
    Properties:
      BucketName: prod-bucket
```

## 资源引用

- 通过 `!Ref` 和 `!GetAtt` 引用参数和资源属性，避免硬编码
- 使用 `DependsOn` 声明隐式依赖无法表达的顺序关系

## 常用函数

基础函数（Ref、Fn::GetAtt、Fn::Join、Fn::If、Fn::Equals 等）LLM 已熟悉，以下是容易用错的复杂函数。其他函数参考 aliyun_doc_search(keywords="ROS 函数", category_id=28850)。

### Fn::Sub

字符串变量替换。`${VarName}` 支持引用参数、伪参数（如 `${ALIYUN::StackId}`）、资源属性（如 `${Resource.Attr}`）。用 `${!VarName}` 保留字面量不替换。

```yaml
# 简写
!Sub "string-${VarName}"

# 带自定义变量映射
Fn::Sub:
  - "string-${Var1}-${Var2}"
  - Var1: value1
    Var2: value2
```

### Fn::Select

从列表按索引/切片，或从字典按 Key 选取。索引从 0 开始，支持负数。第三参数为默认值（可选）。

```yaml
# 按索引
!Select [index, list, defaultValue]

# 切片（start 默认 0，stop 默认 N，step 默认 1）
!Select ["start:stop:step", list]

# 按 Key
!Select [key, map, defaultValue]
```

### Fn::Replace

替换字符串中的子串，支持多个替换映射。

```yaml
Fn::Replace:
  - oldStr1: newStr1
    oldStr2: newStr2
  - originalString
```

### Fn::Jq

对 JSON 数据执行 jq 查询。

```yaml
Fn::Jq:
  - First/All
  - jqScript
  - jsonObject
```

- **First**：返回 jq 查询的第一个匹配值（字符串）
- **All**：返回 jq 查询的所有匹配值（列表）

jqScript 支持 jq 完整语法，包括管道 `|`、过滤 `select()`、变换 `{key: .field}` 等。

## Outputs

所有输出变量必须定义 Label。应用访问链接使用 `Console.` 前缀，会在 ROS 控制台概览页的「使用信息」中展示：

```yaml
Outputs:
  EcsPublicIp:
    Description: ECS 公网 IP
    Label: ECS Public IP
    Value: !GetAtt MyEcs.PublicIp
  Console.NginxUrl:
    Description: Nginx 访问地址
    Label: Nginx URL
    Value:
      !Sub
        - http://${Ip}
        - Ip: !Select [0, !GetAtt MyEcs.PublicIps]
```
