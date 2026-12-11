using System;
using System.Drawing;
using System.Windows.Forms;
internal static class PracticeDesk {
  [STAThread]
  private static void Main() {
    Application.EnableVisualStyles();
    using (var window = new Form {Text="TaskPilot practice desk", ClientSize=new Size(530,310)}) {
      var panel = new FlowLayoutPanel {Dock=DockStyle.Fill, Padding=new Padding(18)};
      var status = new Label { Text="Draft ready", AutoSize=true };
      foreach (var name in "Attendance Timetable Library Downloads Archive Inbox Calendar Reports Notes Projects".Split(' ')) {
        var button = new Button {Text=name, AccessibleName=name, AutoSize=true};
        button.Click += delegate {status.Text=button.Text+" opened";};
        panel.Controls.Add(button);
      }
      panel.Controls.Add(status);
      window.Controls.Add(panel);
      Application.Run(window);
    }
  }
}

